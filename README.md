# Reel Insights - TMDB Movie Analytics

This is about the analysis of around 2,500 movies from The Movie Database (TMDB). I have cleaned the data using Pandas, loaded it into a SQLite database, analysed it using SQL and Pandas, and built a dashboard using Streamlit.

## Problem Statement

Six CSV files are given with the details of movies, genres, cast, crew and keywords. The task is to clean them, store them in a SQL database, and find useful insights about budget, revenue, rating and genres. This can help studios and streaming platforms to decide which movies to make or buy.

## Tools Used

Python, Pandas, SQLite, Matplotlib, Seaborn, Streamlit

## Project Files

| File | Details |
| --- | --- |
| `01_data_cleaning.ipynb` | Cleans the 6 CSV files and creates `tmdb.db` |
| `02_sql_analysis.ipynb` | Answers for the 10 SQL questions |
| `03_pandas_analysis.ipynb` | Answers for the 10 Pandas questions |
| `04_visualizations.ipynb` | 12 charts with insights |
| `app.py` | Streamlit app |
| `run_app_in_colab.ipynb` | Runs the app from Google Colab |
| `requirements.txt` | Required libraries |
| `data/` | 6 CSV files and the database |

## How to Run

**In local**

1. Install the libraries - `pip install -r requirements.txt`
2. Run the notebooks in order, from 01 to 04
3. Run the app - `streamlit run app.py`

**In Google Colab**

1. Keep this folder in Google Drive at `MyDrive/Learning/AIML/TMDB_Movie_Analytics`. If your path is different, please change `base_dir` in the notebooks and the path in `run_app_in_colab.ipynb`.
2. Run the notebooks in order, from 01 to 04
3. Run `run_app_in_colab.ipynb` and open the link shown at the end

## Data Cleaning

| Table | Rows before | Rows after |
| --- | --- | --- |
| movies | 2,509 | 2,503 |
| cast | 24,917 | 24,902 |
| crew | 7,297 | 7,289 |
| genres | 19 | 19 |
| movie_genres | 6,888 | 6,878 |
| movie_keywords | 41,701 | 41,681 |

- Duplicates - 59 duplicate rows are removed
- Null values - 11 missing character names are filled as Unknown
- Data types - `release_date` is converted to date, budget and revenue are converted to integer
- Orphaned rows - Checked with the movies and genres tables, nothing found
- Budget and revenue as 0 - It means unknown in TMDB, so I have not changed it. These movies are left out only when calculating budget, revenue, profit and ROI

## Streamlit App

- Filters - Genre, release year, minimum rating and language, with a live count of the matching movies
- Dashboard - KPI cards, top 10 movies by revenue, movies per genre, budget vs revenue and movies per year
- Query Explorer - All the 10 SQL questions with table, chart and insight

## Top 5 Insights and Recommendations

1. **Budget and revenue are related (0.68), but a high budget does not guarantee a high revenue.** Studios should not decide based on the budget alone.
2. **Budget and rating have almost no relation (-0.12).** A good movie does not need a big budget, so low budget movies also should be considered.
3. **Adventure has the highest average revenue (400 million), and Animation is close (372 million) with a lower budget.** Animation is a good option for a big family movie.
4. **Low budget movies can give the best return.** Horror movies need only 26 million on average and earn around 114 million. So Horror is a good option for a small budget.
5. **War, History and Music have the best ratings, but the difference between genres is less than 1 point.** Streaming platforms should check the rating of each movie and not only the genre.

## Limitations

- This data has mostly the well known movies, so it does not represent all the movies
- Budget and revenue are not adjusted for inflation
- Marketing cost is not available, so the real profit will be less
