# Smart Bank Statement Analyzer 💰

A modern, bright Windows 11 desktop application for analyzing MSUFCU bank statement PDFs with intelligent transaction categorization.

## ✨ Features

### 🧠 Smart Categorization
- **AI-powered recognition** - Automatically categorizes new merchants and places
- **Entertainment tracking** - Recognizes arcades, escape rooms, TopGolf, and fun activities
- **Restaurant detection** - Identifies restaurants by name patterns (grill, bistro, cafe, etc.)
- **Flexible matching** - Uses keyword patterns to categorize unfamiliar transactions

### 📊 Category Breakdown
- **Food & Dining**: Restaurants, Fast Food, Coffee & Tea, Groceries, Food Delivery
- **Entertainment & Fun**: Arcades & Gaming, Movies & Theater, Concerts, Streaming, Sports
- **Transportation**: Rideshare, Gas & Fuel, Public Transit, Parking, Auto Services, Travel
- **Shopping**: Online, Electronics, Clothing, Home & Garden, Department Stores
- **Bills & Utilities**: Phone & Internet, Utilities, Rent & Housing, Insurance
- **Health & Wellness**: Medical, Pharmacy, Fitness
- **Financial**: Transfers, Fees, Income
- **Subscriptions**: Software & Apps, News & Media
- **Education**: Tuition, Books & Supplies

### 🎨 Modern UI
- Bright, clean interface designed for Windows 11
- Easy navigation sidebar
- Beautiful charts and visualizations
- Quick stats dashboard

## 📦 Installation

### Option 1: Easy Install (Recommended)
1. Make sure you have **Python 3.10+** installed from [python.org](https://python.org)
   - ⚠️ Check "Add Python to PATH" during installation!
2. Download all files to a folder
3. Double-click `install.bat` to install dependencies
4. Double-click `run_analyzer.bat` to start the app

### Option 2: Manual Install
```bash
pip install pandas pdfplumber matplotlib customtkinter pillow
python bank_analyzer_app.py
```

## 🚀 Usage

1. Launch the app using `run_analyzer.bat`
2. Click **"📂 Open PDF Statement"** to select your bank statement PDF
3. Explore your spending with:
   - **Overview**: Quick stats and top categories
   - **Transactions**: Filterable list of all transactions
   - **Charts**: Visual spending analysis
   - **Categories**: Detailed category breakdown
   - **Details**: Account information and subscriptions

4. Export your data as CSV or JSON

## 🎮 Smart Recognition Examples

The categorizer intelligently recognizes:

| Transaction | Category | Subcategory |
|-------------|----------|-------------|
| "ROUND1 ENTERTAINMENT" | Entertainment & Fun | Arcades & Gaming |
| "DAVE & BUSTERS" | Entertainment & Fun | Arcades & Gaming |
| "ESCAPE ROOM XYZ" | Entertainment & Fun | Arcades & Gaming |
| "TOPGOLF" | Entertainment & Fun | Arcades & Gaming |
| "SKY ZONE TRAMPOLINE" | Entertainment & Fun | Arcades & Gaming |
| "MARIO'S ITALIAN GRILL" | Food & Dining | Restaurants |
| "THE CURRY KITCHEN" | Food & Dining | Restaurants |
| "SAKURA SUSHI BAR" | Food & Dining | Restaurants |
| "AMC THEATERS" | Entertainment & Fun | Movies & Theater |
| "TICKETMASTER" | Entertainment & Fun | Concerts & Events |

## 📁 Files Included

- `bank_analyzer_app.py` - Main application
- `requirements.txt` - Python dependencies
- `install.bat` - Windows installer script
- `run_analyzer.bat` - Windows launcher script
- `README.md` - This file

## 🔧 Requirements

- Windows 10/11
- Python 3.10 or higher
- 50MB disk space for dependencies

## 💡 Tips

- The app works best with MSUFCU bank statements but can be adapted for others
- Transaction categorization improves with pattern matching - common merchants are pre-mapped
- Use the category filter in Transactions view to focus on specific spending areas
- Export to CSV for further analysis in Excel

---
