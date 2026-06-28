# 📚 Web Scraping using BeautifulSoup

## 📌 Project Overview

This project demonstrates web scraping using Python by extracting book information from the **Books to Scrape** website. The scraper collects data such as book title, price, rating, availability, product link, and image link, then stores the extracted data in CSV and Excel formats for further analysis.

This project was developed as part of the **CodeAlpha Python Programming Internship – Task 1 (Web Scraping)**.

---

## 🎯 Objectives

- Learn the fundamentals of web scraping.
- Extract structured data from a public website.
- Understand HTML page structure using BeautifulSoup.
- Store scraped data in a structured dataset.
- Export the dataset to CSV and Excel formats.

---

## 🛠️ Technologies Used

- Python 3
- Requests
- BeautifulSoup (bs4)
- Pandas
- OpenPyXL

---

## 📂 Website Used

https://books.toscrape.com/

This website is designed specifically for learning web scraping.

---

## ✨ Features

- Scrapes book information from multiple pages.
- Extracts:
  - Book Title
  - Price
  - Rating
  - Availability
  - Product Link
  - Image Link
- Handles HTTP requests efficiently.
- Includes error handling.
- Removes duplicate records.
- Saves data to CSV and Excel.
- Displays summary statistics.
- Calculates execution time.

---

## 📁 Project Structure

```
TASK1_WebScraping/
│
├── task1.py
├── books_dataset.csv
├── books_dataset.xlsx
├── README.md
└── rating_distribution.png (Optional)
```

---

## 📦 Installation

### Clone the Repository

```bash
git clone https://github.com/YourUsername/Web-Scraping-BooksToScrape.git
```

### Move into the Project Folder

```bash
cd Web-Scraping-BooksToScrape
```

### Install Required Libraries

```bash
pip install requests
pip install beautifulsoup4
pip install pandas
pip install openpyxl
```

or

```bash
pip install -r requirements.txt
```

---

## ▶️ How to Run

Run the Python script:

```bash
python task1.py
```

---

## 📊 Sample Output

```
============================================================
BOOKS TO SCRAPE WEB SCRAPER
============================================================

Scraping Page 1/10...
Scraping Page 2/10...
...
Scraping Page 10/10...

============================================================
SCRAPING COMPLETED
============================================================

Total Books Scraped : 200

Average Price : £35.07

Execution Time : 3.85 seconds
```

---

## 📄 Output Files

The program generates the following files:

- books_dataset.csv
- books_dataset.xlsx

---

## 📈 Dataset Fields

| Column |
|----------|
| Title |
| Price (£) |
| Rating |
| Availability |
| Product Link |
| Image Link |

---

## 🚀 Future Improvements

- Scrape all available pages automatically.
- Store data in a SQL database.
- Build a web dashboard using Streamlit.
- Export data as JSON.
- Schedule automated scraping.
- Perform data visualization using Matplotlib.

---

## 📚 Learning Outcomes

Through this project, I learned:

- Web scraping fundamentals
- HTML parsing using BeautifulSoup
- Sending HTTP requests using Requests
- Data cleaning using Pandas
- Exporting datasets to CSV and Excel
- Error handling in Python
- Creating reusable Python scripts

---

## 👩‍💻 Author

**Varshinee**

Computer Science and Engineering Student

Python | Java | Front-End Development | Data Analytics | Machine Learning Enthusiast

---

## ⭐ Acknowledgement

This project was completed as part of the **CodeAlpha Python Programming Internship**.