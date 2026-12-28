import os
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import streamlit as st
from streamlit_option_menu import option_menu

st.set_page_config(page_title='Reel Insights', layout='wide')

# Data folder should be in the same place as this file
base_dir = os.path.dirname(os.path.abspath(__file__)) + '/data/'


# ---------- Common functions ----------

# Run any SQL query and return the result as a DataFrame
def run_query(sql):
  conn = sqlite3.connect(base_dir + 'tmdb.db')
  df = pd.read_sql(sql, conn)
  conn.close()
  return df


# Load the tables only once. Without the cache, it will load again for every click
@st.cache_data
def load_data():
  movies_df = run_query('SELECT * FROM movies')
  movies_df['release_date'] = pd.to_datetime(movies_df['release_date'])
  movies_df['year'] = movies_df['release_date'].dt.year
  cast_df = run_query('SELECT movie_id, person_id FROM "cast"')
  genres_df = run_query('''
  SELECT mg.movie_id, g.genre_name
  FROM movie_genres mg
  JOIN genres g ON mg.genre_id = g.genre_id
  ''')
  return movies_df, cast_df, genres_df


# Apply the selected filters on the movies
def filter_movies(movies_df, genres_df):
  start_year, end_year = st.session_state['years']
  df = movies_df[(movies_df['year'] >= start_year) & (movies_df['year'] <= end_year)]
  df = df[df['vote_average'] >= st.session_state['min_rating']]

  if st.session_state['language'] != 'All':
    df = df[df['original_language'] == st.session_state['language']]

  # If no genre is selected, then show all the genres
  if st.session_state['genres']:
    genre_movies = genres_df[genres_df['genre_name'].isin(st.session_state['genres'])]
    df = df[df['movie_id'].isin(genre_movies['movie_id'])]

  return df


# Bar chart, used in the Dashboard and Query Explorer pages
def show_bar_chart(df, x, y, x_label):
  fig, ax = plt.subplots(figsize=(8, 5))
  sns.barplot(data=df, x=x, y=y, color='steelblue', ax=ax)
  ax.set_xlabel(x_label)
  ax.set_ylabel('')
  st.pyplot(fig)
  plt.close(fig)


# Line chart for the number of movies in each year
def show_year_chart(df):
  movies_per_year = pd.to_datetime(df['release_date']).dt.year.value_counts().sort_index()
  fig, ax = plt.subplots(figsize=(8, 5))
  ax.plot(movies_per_year.index, movies_per_year.values, marker='o', markersize=3)
  ax.yaxis.get_major_locator().set_params(integer=True)  # Movie count should not be in decimals
  ax.set_xlabel('Year')
  ax.set_ylabel('Number of Movies')
  st.pyplot(fig)
  plt.close(fig)


# ---------- Queries for the Query Explorer page ----------

# Each question has the SQL, columns for the chart and the insight
# If x is 'release_date', then the year chart is shown
queries = {
  '1. List all movies in the Action genre released after 2015, showing title and release date.': {
    'sql': '''
SELECT m.title, m.release_date
FROM movies m
JOIN movie_genres mg ON m.movie_id = mg.movie_id
JOIN genres g ON mg.genre_id = g.genre_id
WHERE g.genre_name = 'Action' AND m.release_date > '2015-12-31'
ORDER BY m.release_date
''',
    'x': 'release_date', 'y': '', 'label': '',
    'insight': '268 Action movies are released after 2015. It is around one third of all the Action movies in this data.'
  },
  '2. Find the top 10 highest-grossing movies along with the genre(s) each belongs to.': {
    'sql': '''
SELECT m.title, m.revenue, GROUP_CONCAT(g.genre_name, ', ') AS genres
FROM movies m
JOIN movie_genres mg ON m.movie_id = mg.movie_id
JOIN genres g ON mg.genre_id = g.genre_id
GROUP BY m.movie_id
ORDER BY m.revenue DESC
LIMIT 10
''',
    'x': 'revenue', 'y': 'title', 'label': 'Revenue ($)',
    'insight': 'Avatar is the highest with 2.92 billion dollars. Most of the top 10 movies are part of a series, except Titanic.'
  },
  '3. Calculate the average budget and average revenue for each genre, sorted by average revenue descending.': {
    'sql': '''
SELECT g.genre_name, AVG(NULLIF(m.budget, 0)) AS avg_budget, AVG(NULLIF(m.revenue, 0)) AS avg_revenue
FROM movies m
JOIN movie_genres mg ON m.movie_id = mg.movie_id
JOIN genres g ON mg.genre_id = g.genre_id
GROUP BY g.genre_name
ORDER BY avg_revenue DESC
''',
    'x': 'avg_revenue', 'y': 'genre_name', 'label': 'Average Revenue ($)',
    'insight': 'Adventure has the highest average revenue (400 million), but it also needs the highest budget (111 million).'
  },
  '4. List the top 10 actors who have appeared in the most movies in the dataset.': {
    'sql': '''
SELECT actor_name, COUNT(DISTINCT movie_id) AS movie_count
FROM "cast"
GROUP BY person_id
ORDER BY movie_count DESC
LIMIT 10
''',
    'x': 'movie_count', 'y': 'actor_name', 'label': 'Number of Movies',
    'insight': 'Samuel L. Jackson is first with 39 movies, then Robert De Niro and Brad Pitt with 38 each.'
  },
  '5. Find all directors who have directed more than 3 movies, along with their movie count.': {
    'sql': '''
SELECT person_name, COUNT(DISTINCT movie_id) AS movie_count
FROM crew
WHERE job = 'Director'
GROUP BY person_id
HAVING movie_count > 3
ORDER BY movie_count DESC
''',
    'x': 'movie_count', 'y': 'person_name', 'label': 'Number of Movies',
    'insight': '217 directors have more than 3 movies and Steven Spielberg is first with 27.'
  },
  '6. List the top 10 most frequently used keywords across all movies.': {
    'sql': '''
SELECT keyword_name, COUNT(*) AS keyword_count
FROM movie_keywords
GROUP BY keyword_id
ORDER BY keyword_count DESC
LIMIT 10
''',
    'x': 'keyword_count', 'y': 'keyword_name', 'label': 'Number of Movies',
    'insight': 'Movies based on books (449) and sequels (416) are the most common. So existing stories are used a lot.'
  },
  '7. Find movies where the budget was above the overall average budget but the revenue was below the overall average revenue.': {
    'sql': '''
SELECT title, budget, revenue
FROM movies
WHERE budget > (SELECT AVG(budget) FROM movies WHERE budget > 0)
AND revenue < (SELECT AVG(revenue) FROM movies WHERE revenue > 0)
AND revenue > 0
ORDER BY budget DESC
''',
    'x': 'budget', 'y': 'title', 'label': 'Budget ($)',
    'insight': '273 movies had a high budget but low revenue. Some of them are released mainly for streaming, so it does not always mean that the movie failed.'
  },
  '8. List all actors who have appeared in a movie directed by a specific director (Christopher Nolan).': {
    'sql': '''
SELECT c.actor_name, COUNT(DISTINCT c.movie_id) AS movie_count
FROM "cast" c
JOIN crew cr ON c.movie_id = cr.movie_id
WHERE cr.job = 'Director' AND cr.person_name = 'Christopher Nolan'
GROUP BY c.person_id
ORDER BY movie_count DESC
''',
    'x': 'movie_count', 'y': 'actor_name', 'label': 'Number of Movies',
    'insight': '84 actors have worked in Christopher Nolan movies. Michael Caine is the most repeated actor.'
  },
  '9. Find the genre with the highest average rating, considering only genres with at least 20 movies.': {
    'sql': '''
SELECT g.genre_name, COUNT(*) AS movie_count, AVG(m.vote_average) AS avg_rating
FROM movies m
JOIN movie_genres mg ON m.movie_id = mg.movie_id
JOIN genres g ON mg.genre_id = g.genre_id
GROUP BY g.genre_name
HAVING movie_count >= 20
ORDER BY avg_rating DESC
''',
    'x': 'avg_rating', 'y': 'genre_name', 'label': 'Average Rating',
    'insight': 'War is the highest rated genre with 7.36. History and Music are very close to it.'
  },
  '10. List the top 10 movies with the highest number of keywords tagged to them.': {
    'sql': '''
SELECT m.title, COUNT(*) AS keyword_count
FROM movies m
JOIN movie_keywords mk ON m.movie_id = mk.movie_id
GROUP BY m.movie_id
ORDER BY keyword_count DESC
LIMIT 10
''',
    'x': 'keyword_count', 'y': 'title', 'label': 'Number of Keywords',
    'insight': 'Smile 2 has 98 keywords, which is the highest. More keywords does not mean a better movie.'
  }
}


# ---------- Pages ----------

def show_home(movies_df):
  st.write('This app shows the analysis of ' + str(len(movies_df)) + ' movies from The Movie Database (TMDB).')
  st.write('- **Filters** - Select the genre, year, rating and language')
  st.write('- **Dashboard** - KPIs and charts for the selected filters')
  st.write('- **Query Explorer** - Answers for the 10 SQL questions')


def show_filters(movies_df, genres_df):
  st.subheader('Filters', divider='rainbow')

  # key saves the selected value in st.session_state
  st.multiselect('Genre (leave it empty for all genres)', sorted(genres_df['genre_name'].unique()), key='genres')
  st.slider('Release Year', int(movies_df['year'].min()), int(movies_df['year'].max()), key='years')
  st.slider('Minimum Rating', 0.0, 10.0, step=0.5, key='min_rating')
  st.selectbox('Language', ['All'] + sorted(movies_df['original_language'].unique()), key='language')

  filtered_df = filter_movies(movies_df, genres_df)
  st.metric('Movies matching the filters', len(filtered_df))
  st.dataframe(filtered_df[['title', 'year', 'original_language', 'vote_average', 'revenue']], hide_index=True)


def show_dashboard(movies_df, cast_df, genres_df):
  filtered_df = filter_movies(movies_df, genres_df)

  if filtered_df.empty:
    st.warning('No movies found. Please change the filters.')
    return

  # Take the genres and actors of the filtered movies only
  filtered_genres_df = genres_df[genres_df['movie_id'].isin(filtered_df['movie_id'])]
  filtered_cast_df = cast_df[cast_df['movie_id'].isin(filtered_df['movie_id'])]

  # KPI cards
  k1, k2, k3, k4 = st.columns(4)
  k1.metric('Total Movies', len(filtered_df))
  k2.metric('Total Genres', filtered_genres_df['genre_name'].nunique())
  k3.metric('Total Actors', filtered_cast_df['person_id'].nunique())
  k4.metric('Average Rating', round(filtered_df['vote_average'].mean(), 2))

  # 0 means unknown, so remove those movies for the budget and revenue charts
  money_df = filtered_df[(filtered_df['budget'] > 0) & (filtered_df['revenue'] > 0)].copy()
  money_df['budget_million'] = money_df['budget'] / 1000000
  money_df['revenue_million'] = money_df['revenue'] / 1000000
  revenue_df = filtered_df[filtered_df['revenue'] > 0].copy()
  revenue_df['revenue_million'] = revenue_df['revenue'] / 1000000

  c1, c2, c3 = st.columns([0.45, 0.1, 0.45])
  with c1:
    st.subheader('Top 10 Movies by Revenue', divider='rainbow')
    top_df = revenue_df.sort_values(by='revenue', ascending=False).head(10)
    # Add the year also, because remakes have the same title
    top_df['movie'] = top_df['title'] + ' (' + top_df['year'].astype(str) + ')'
    show_bar_chart(top_df, 'revenue_million', 'movie', 'Revenue (million $)')

    st.subheader('Budget vs Revenue', divider='rainbow')
    fig, ax = plt.subplots(figsize=(8, 5))
    sns.scatterplot(data=money_df, x='budget_million', y='revenue_million', alpha=0.5, ax=ax)
    ax.set_xlabel('Budget (million $)')
    ax.set_ylabel('Revenue (million $)')
    st.pyplot(fig)
    plt.close(fig)

  with c3:
    st.subheader('Movies per Genre', divider='rainbow')
    genre_count_df = filtered_genres_df['genre_name'].value_counts().reset_index()
    show_bar_chart(genre_count_df, 'count', 'genre_name', 'Number of Movies')

    st.subheader('Movies Released per Year', divider='rainbow')
    show_year_chart(filtered_df)

  # Text insight, it changes based on the filters
  st.subheader('Insight', divider='rainbow')
  genre_revenue = filtered_genres_df.merge(revenue_df, on='movie_id').groupby('genre_name')['revenue'].sum()
  if genre_revenue.empty:
    st.info('Revenue is not available for the selected movies.')
  else:
    st.info('Highest grossing genre in this selection is ' + genre_revenue.idxmax()
            + ' and the highest grossing movie is ' + top_df.iloc[0]['movie'] + '.')


def show_query_explorer():
  option = st.selectbox('Select a query', list(queries.keys()))
  query = queries[option]

  df = run_query(query['sql'])
  st.write('Total rows: ' + str(len(df)))
  st.dataframe(df, hide_index=True)

  with st.expander('Show SQL'):
    st.code(query['sql'], language='sql')

  if query['x'] == 'release_date':
    st.subheader('Movies Released per Year', divider='rainbow')
    show_year_chart(df)
  else:
    # Only the first 20 rows are used, because the chart is not readable with more rows
    st.subheader('Chart', divider='rainbow')
    show_bar_chart(df.head(20), query['x'], query['y'], query['label'])

  st.info(query['insight'])


# ---------- App starts here ----------

st.title('Reel Insights')

# Show a clear message if the database is not created yet
if not os.path.exists(base_dir + 'tmdb.db'):
  st.error('tmdb.db is not found in the data folder. Please run 01_data_cleaning.ipynb first.')
  st.stop()

movies_df, cast_df, genres_df = load_data()

# Default values for the filters
default_filters = {
  'genres': [],
  'years': (int(movies_df['year'].min()), int(movies_df['year'].max())),
  'min_rating': 0.0,
  'language': 'All'
}

# Streamlit removes the filter values when we move to another page, so save them again here
for name, value in default_filters.items():
  st.session_state[name] = st.session_state.get(name, value)

with st.sidebar:
  selected = option_menu('Main Menu', ['Home', 'Filters', 'Dashboard', 'Query Explorer'],
                         icons=['house', 'gear', 'bar-chart', 'search'], menu_icon='cast', default_index=0)

if selected == 'Home':
  show_home(movies_df)

if selected == 'Filters':
  show_filters(movies_df, genres_df)

if selected == 'Dashboard':
  show_dashboard(movies_df, cast_df, genres_df)

if selected == 'Query Explorer':
  show_query_explorer()
