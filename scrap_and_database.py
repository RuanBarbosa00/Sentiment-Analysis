import feedparser
from newspaper import Article
from textblob import TextBlob
import sqlite3
import pandas as pd
from datetime import datetime

# Create a local database file
local_database = sqlite3.connect('database.db')
database_cursor = local_database.cursor()

# Create a table to save news and sentiments
database_cursor.execute('''
    CREATE TABLE IF NOT EXISTS SentimentResults (
        Title TEXT,
        Year TEXT,
        Text TEXT,
        Score REAL,
        Sentiment TEXT
    )
''')
local_database.commit()

# We get news from CNN RSS feed
rss_link = "http://rss.cnn.com/rss/cnn_topstories.rss"
news_feed = feedparser.parse(rss_link)

article_count = 0
max_articles = 100

for item in news_feed.entries:
    # Stop when we reach 100 articles
    if article_count >= max_articles:
        break
        
    try:
        # Download the text of the news article
        news_article = Article(item.link)
        news_article.download()
        news_article.parse()
        
        # Get basic information
        news_title = news_article.title
        news_year = str(datetime.now().year)
        
        # Get the first 400 characters of the text and remove new lines
        news_text = news_article.text.replace('\n', ' ')[:400] 
        
        # Ignore empty or very short articles
        if len(news_text) < 20:
            continue
            
        # Check if the text is positive, negative or neutral using TextBlob
        sentiment_score = TextBlob(news_text).sentiment.polarity
        
        if sentiment_score > 0:
            sentiment_result = 'Positive'
        elif sentiment_score < 0:
            sentiment_result = 'Negative'
        else:
            sentiment_result = 'Neutral'
            
        # Save everything into our local database
        database_cursor.execute('''
            INSERT INTO SentimentResults (Title, Year, Text, Score, Sentiment)
            VALUES (?, ?, ?, ?, ?)
        ''', (news_title, news_year, news_text, sentiment_score, sentiment_result))
        
        article_count = article_count + 1
        print("Success - Downloaded: " + news_title)
        
    except Exception as error:
        # If there is an error downloading one article, ignore and continue
        continue

# Save changes to the database
local_database.commit()

# Read the database and save as a CSV file
data_table = pd.read_sql_query("SELECT * FROM SentimentResults", local_database)
csv_file_name = "data.csv"
data_table.to_csv(csv_file_name, index=False)

# Close database connection
local_database.close()
print("Process Finished" + csv_file_name)