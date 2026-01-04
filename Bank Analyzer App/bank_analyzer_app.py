#!/usr/bin/env python3
"""
Smart Bank Statement Analyzer - Windows 11 Desktop Application
A modern, bright GUI application to analyze bank statement PDFs with AI-powered categorization

Requirements:
    pip install pandas pdfplumber matplotlib customtkinter pillow

Usage:
    python bank_analyzer_app.py
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
import pdfplumber
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import re
import json
import os
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import threading

# Theme Configuration
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

COLORS = {
    'primary': '#3B82F6', 'primary_hover': '#2563EB', 'success': '#10B981',
    'warning': '#F59E0B', 'danger': '#EF4444', 'background': '#F8FAFC',
    'card': '#FFFFFF', 'text': '#1E293B', 'text_secondary': '#64748B',
    'border': '#E2E8F0', 'accent1': '#8B5CF6', 'accent2': '#EC4899', 'accent3': '#06B6D4',
}

@dataclass
class Transaction:
    post_date: str
    trans_date: Optional[str]
    amount: float
    balance: float
    description: str
    category: str = ""
    subcategory: str = ""
    merchant: str = ""
    is_recurring: bool = False

@dataclass
class Account:
    name: str
    account_id: str
    account_type: str
    dividends_ytd: float = 0.0
    opening_balance: float = 0.0
    closing_balance: float = 0.0
    apy: Optional[float] = None
    transactions: List[Transaction] = field(default_factory=list)
    
    @property
    def net_change(self) -> float:
        return self.closing_balance - self.opening_balance

@dataclass
class BankStatement:
    statement_period_start: str
    statement_period_end: str
    account_number: str
    customer_name: str
    customer_address: str
    bank_name: str = ""
    accounts: List[Account] = field(default_factory=list)
    year_to_date_dividends: float = 0.0
    
    @property
    def total_balance(self) -> float:
        return sum(a.closing_balance for a in self.accounts)
    
    def to_dataframe(self) -> pd.DataFrame:
        rows = []
        for account in self.accounts:
            for trans in account.transactions:
                if trans.amount != 0:
                    rows.append({
                        'Account': account.name, 'Date': trans.post_date,
                        'Amount': trans.amount, 'Balance': trans.balance,
                        'Category': trans.category, 'Subcategory': trans.subcategory,
                        'Merchant': trans.merchant, 'Description': trans.description[:50]
                    })
        return pd.DataFrame(rows)


class SmartCategorizer:
    """Intelligent transaction categorizer with extensive keyword patterns"""
    
    CATEGORY_RULES = {
        'Food & Dining': {
            'subcategories': {
                'Restaurants': {
                    'keywords': ['restaurant', 'grill', 'bistro', 'cafe', 'diner', 'kitchen', 
                                 'eatery', 'tavern', 'pub', 'steakhouse', 'pizzeria', 'trattoria',
                                 'cantina', 'seafood', 'sushi', 'ramen', 'pho', 'thai', 'indian',
                                 'chinese', 'mexican', 'italian', 'japanese', 'korean', 'vietnamese',
                                 'mediterranean', 'greek', 'french', 'bbq', 'barbecue', 'curry',
                                 'harpers', 'applebee', 'chili', 'outback', 'olive garden',
                                 'red lobster', 'cheesecake factory', 'dennys', 'ihop', 'waffle'],
                    'indicators': ['llc dining', 'food service', 'catering']
                },
                'Fast Food': {
                    'keywords': ['mcdonalds', 'burger king', 'wendys', 'taco bell', 'kfc',
                                 'popeyes', 'chick-fil-a', 'sonic', 'arbys', 'five guys',
                                 'in-n-out', 'whataburger', 'subway', 'jimmy johns', 'jersey mikes',
                                 'chipotle', 'qdoba', 'moes', 'panda express', 'wingstop',
                                 'dominos', 'pizza hut', 'papa johns', 'little caesars', 'panera',
                                 'steak n shake', 'del taco', 'cook out', 'wawa', 'sheetz',
                                 'dunkin', 'starbucks', 'tim hortons', 'krispy kreme',
                                 'dairy queen', 'smoothie king', 'jamba', 'tropical smoothie'],
                    'indicators': ['quick service', 'drive thru', 'qsr']
                },
                'Coffee & Tea': {
                    'keywords': ['starbucks', 'dunkin', 'coffee', 'espresso', 'latte', 'cafe',
                                 'peets', 'caribou', 'dutch bros', 'biggby', 'tea', 'boba',
                                 'bubble tea', 'kung fu tea', 'gong cha', 'tiger sugar'],
                    'indicators': ['roasters', 'brewing', 'barista']
                },
                'Groceries': {
                    'keywords': ['kroger', 'walmart', 'target', 'meijer', 'aldi', 'lidl',
                                 'costco', 'sams club', 'bjs', 'whole foods', 'trader joes',
                                 'safeway', 'albertsons', 'publix', 'wegmans', 'heb',
                                 'food lion', 'giant', 'sprouts', 'fresh market',
                                 'marketplace', 'supermarket', 'grocery', 'food mart'],
                    'indicators': ['food', 'market', 'fresh', 'produce', 'organic']
                },
                'Food Delivery': {
                    'keywords': ['doordash', 'uber eats', 'ubereats', 'grubhub', 'postmates',
                                 'instacart', 'shipt', 'gopuff', 'hellofresh', 'blue apron'],
                    'indicators': ['delivery', 'meal kit']
                },
            }
        },
        'Entertainment & Fun': {
            'subcategories': {
                'Arcades & Gaming': {
                    'keywords': ['arcade', 'dave and buster', 'dave & buster', 'round1',
                                 'main event', 'bowlero', 'lucky strike', 'pinball',
                                 'laser tag', 'go kart', 'mini golf', 'putt putt',
                                 'fun zone', 'game room', 'gaming', 'esports',
                                 'vr arcade', 'escape room', 'axe throwing', 'top golf', 'topgolf',
                                 'gameworks', 'chuck e cheese', 'trampoline', 'sky zone',
                                 'urban air', 'bounce', 'altitude', 'defy'],
                    'indicators': ['amusement', 'games', 'play', 'entertainment center', 'fun']
                },
                'Movies & Theater': {
                    'keywords': ['cinema', 'movie', 'theatre', 'theater', 'amc', 'regal',
                                 'cinemark', 'alamo drafthouse', 'imax', 'broadway',
                                 'playhouse', 'opera', 'symphony', 'ballet', 'comedy club', 'improv'],
                    'indicators': ['entertainment', 'show', 'performance', 'tickets']
                },
                'Concerts & Events': {
                    'keywords': ['ticketmaster', 'livenation', 'live nation', 'stubhub',
                                 'seatgeek', 'axs', 'eventbrite', 'concert', 'festival',
                                 'amphitheatre', 'arena', 'stadium', 'venue'],
                    'indicators': ['event', 'live', 'tickets', 'admission']
                },
                'Streaming & Digital': {
                    'keywords': ['netflix', 'hulu', 'disney+', 'disneyplus', 'hbo', 'max',
                                 'amazon prime', 'apple tv', 'peacock', 'paramount+',
                                 'espn+', 'youtube', 'twitch', 'crunchyroll', 'spotify',
                                 'apple music', 'pandora', 'audible', 'kindle', 'medium',
                                 'patreon', 'xbox', 'playstation', 'nintendo', 'steam'],
                    'indicators': ['streaming', 'subscription', 'digital', 'online']
                },
                'Sports & Recreation': {
                    'keywords': ['bowling', 'pool hall', 'billiards', 'ice rink', 'skating',
                                 'rock climbing', 'golf course', 'driving range', 'tennis',
                                 'batting cage', 'paintball', 'airsoft', 'shooting range'],
                    'indicators': ['recreation', 'sports facility', 'athletic']
                },
            }
        },
        'Transportation': {
            'subcategories': {
                'Rideshare': {
                    'keywords': ['uber', 'lyft', 'via', 'taxi', 'cab'],
                    'indicators': ['ride', 'trip', 'fare']
                },
                'Gas & Fuel': {
                    'keywords': ['shell', 'chevron', 'exxon', 'mobil', 'bp', 'marathon',
                                 'speedway', 'circle k', 'pilot', 'flying j', 'loves',
                                 'racetrac', 'quiktrip', 'qt', 'wawa', 'sheetz', 'caseys',
                                 'murphyusa', 'murphy', 'fuel', 'gas station', 'petrol',
                                 'sunoco', 'valero', 'phillips 66', 'citgo', 'arco'],
                    'indicators': ['fuel', 'gas', 'petroleum', 'diesel']
                },
                'Public Transit': {
                    'keywords': ['mta', 'cta', 'bart', 'metro', 'subway', 'bus', 'transit',
                                 'amtrak', 'greyhound', 'megabus', 'michigan flyer', 'train'],
                    'indicators': ['transit', 'fare', 'ticket', 'pass']
                },
                'Parking': {
                    'keywords': ['parking', 'parkwhiz', 'spothero', 'meter', 'garage', 'valet'],
                    'indicators': ['park', 'lot', 'garage', 'meter']
                },
                'Auto Services': {
                    'keywords': ['jiffy lube', 'valvoline', 'pep boys', 'firestone',
                                 'goodyear', 'discount tire', 'midas', 'car wash',
                                 'autozone', 'oreilly', 'advance auto', 'napa',
                                 'oil change', 'tire', 'brake', 'mechanic'],
                    'indicators': ['auto', 'car', 'vehicle', 'service', 'repair']
                },
                'Travel': {
                    'keywords': ['airline', 'delta', 'american airlines', 'united', 'southwest',
                                 'jetblue', 'expedia', 'booking.com', 'hotels.com', 'kayak',
                                 'airbnb', 'vrbo', 'marriott', 'hilton', 'hyatt',
                                 'hertz', 'avis', 'enterprise', 'car rental'],
                    'indicators': ['travel', 'trip', 'vacation', 'flight', 'hotel', 'rental']
                }
            }
        },
        'Shopping': {
            'subcategories': {
                'Online Shopping': {
                    'keywords': ['amazon', 'ebay', 'etsy', 'wish', 'aliexpress',
                                 'wayfair', 'overstock', 'zappos', 'chewy', 'newegg',
                                 'mercari', 'poshmark', 'shein', 'temu'],
                    'indicators': ['online', '.com', 'ecommerce', 'marketplace']
                },
                'Electronics': {
                    'keywords': ['best buy', 'bestbuy', 'apple store', 'microsoft store',
                                 'gamestop', 'micro center', 'staples', 'office depot'],
                    'indicators': ['electronics', 'tech', 'computer', 'phone', 'device']
                },
                'Clothing & Fashion': {
                    'keywords': ['nordstrom', 'macys', 'jcpenney', 'kohls', 'gap', 'old navy',
                                 'h&m', 'zara', 'uniqlo', 'forever 21', 'express',
                                 'american eagle', 'urban outfitters', 'lululemon', 'nike',
                                 'adidas', 'foot locker', 'ross', 'tj maxx', 'marshalls'],
                    'indicators': ['apparel', 'clothing', 'fashion', 'wear', 'shoes', 'boutique']
                },
                'Home & Garden': {
                    'keywords': ['home depot', 'lowes', 'menards', 'ace hardware',
                                 'bed bath', 'ikea', 'at home', 'homegoods', 'world market',
                                 'container store', 'furniture'],
                    'indicators': ['home', 'furniture', 'decor', 'garden', 'hardware']
                },
                'Department Stores': {
                    'keywords': ['walmart', 'target', 'costco', 'sams club', 'bjs',
                                 'dollar general', 'dollar tree', 'family dollar', 'five below'],
                    'indicators': ['retail', 'store', 'shopping', 'merchandise']
                },
                'Convenience Stores': {
                    'keywords': ['7-eleven', '7eleven', 'circle k', 'wawa', 'sheetz',
                                 'quiktrip', 'caseys', 'speedway', 'conrads', 'oades',
                                 'party store', 'liquor store', 'corner store', 'convenience'],
                    'indicators': ['convenience', 'quick', 'corner', 'mini', 'mart']
                }
            }
        },
        'Bills & Utilities': {
            'subcategories': {
                'Phone & Internet': {
                    'keywords': ['verizon', 'at&t', 'att', 't-mobile', 'tmobile', 'sprint',
                                 'mint mobile', 'visible', 'cricket', 'boost',
                                 'comcast', 'xfinity', 'spectrum', 'cox', 'frontier'],
                    'indicators': ['wireless', 'mobile', 'cellular', 'internet', 'broadband', 'cable']
                },
                'Utilities': {
                    'keywords': ['electric', 'power', 'energy', 'gas company', 'water',
                                 'sewer', 'trash', 'waste', 'utility', 'dte', 'consumers energy'],
                    'indicators': ['utility', 'electric', 'power', 'gas', 'water', 'municipal']
                },
                'Rent & Housing': {
                    'keywords': ['rent', 'apartment', 'lease', 'housing', 'property management',
                                 'skyvue', 'hoa', 'homeowners', 'mortgage', 'landlord'],
                    'indicators': ['rent', 'lease', 'housing', 'apartment', 'residence']
                },
                'Insurance': {
                    'keywords': ['geico', 'progressive', 'state farm', 'allstate', 'liberty mutual',
                                 'farmers', 'nationwide', 'usaa', 'metlife', 'aetna', 'cigna',
                                 'united health', 'anthem', 'blue cross', 'humana'],
                    'indicators': ['insurance', 'premium', 'policy', 'coverage']
                }
            }
        },
        'Health & Wellness': {
            'subcategories': {
                'Medical': {
                    'keywords': ['hospital', 'medical', 'clinic', 'doctor', 'physician',
                                 'dentist', 'dental', 'optometrist', 'urgent care',
                                 'laboratory', 'therapy', 'trust medical', 'sparrow'],
                    'indicators': ['health', 'medical', 'care', 'treatment', 'patient']
                },
                'Pharmacy': {
                    'keywords': ['cvs', 'walgreens', 'rite aid', 'pharmacy', 'rx',
                                 'prescription', 'medication', 'drug store'],
                    'indicators': ['pharmacy', 'prescription', 'rx', 'medication']
                },
                'Fitness': {
                    'keywords': ['planet fitness', 'anytime fitness', 'la fitness', 'equinox',
                                 'lifetime', 'orangetheory', 'crossfit', 'ymca', 'gym',
                                 'yoga', 'pilates', 'barre', 'peloton', 'soulcycle'],
                    'indicators': ['fitness', 'gym', 'workout', 'exercise', 'training']
                },
            }
        },
        'Financial': {
            'subcategories': {
                'Transfer': {
                    'keywords': ['zelle', 'venmo', 'paypal', 'cash app', 'transfer',
                                 'computerline', 'direct deposit', 'autopay', 'bill pay'],
                    'indicators': ['transfer', 'payment', 'send', 'receive']
                },
                'Fees': {
                    'keywords': ['fee', 'service charge', 'atm fee', 'overdraft', 'nsf'],
                    'indicators': ['fee', 'charge', 'penalty']
                },
                'Income': {
                    'keywords': ['payroll', 'salary', 'direct deposit', 'paycheck',
                                 'dividend', 'interest', 'refund'],
                    'indicators': ['deposit', 'credit', 'income']
                }
            }
        },
        'Subscriptions': {
            'subcategories': {
                'Software & Apps': {
                    'keywords': ['claude', 'anthropic', 'chatgpt', 'openai', 'microsoft 365',
                                 'adobe', 'dropbox', 'google one', 'icloud', 'lastpass',
                                 'nordvpn', 'notion', 'evernote', 'zoom', 'canva', 'grammarly'],
                    'indicators': ['subscription', 'monthly', 'annual', 'premium', 'pro']
                },
                'News & Media': {
                    'keywords': ['new york times', 'nyt', 'washington post', 'wsj',
                                 'wall street journal', 'economist', 'magazine', 'newspaper'],
                    'indicators': ['subscription', 'media', 'news']
                },
            }
        },
        'Education': {
            'subcategories': {
                'Tuition & Fees': {
                    'keywords': ['university', 'college', 'tuition', 'msu', 'michigan state',
                                 'student', 'bursar', 'school'],
                    'indicators': ['education', 'academic', 'tuition']
                },
                'Books & Supplies': {
                    'keywords': ['bookstore', 'textbook', 'chegg', 'barnes noble'],
                    'indicators': ['book', 'textbook', 'supply']
                },
            }
        },
    }
    
    KNOWN_MERCHANTS = {
        'mcdonalds': ("McDonald's", 'Food & Dining', 'Fast Food'),
        'burger king': ('Burger King', 'Food & Dining', 'Fast Food'),
        'wendys': ("Wendy's", 'Food & Dining', 'Fast Food'),
        'chipotle': ('Chipotle', 'Food & Dining', 'Fast Food'),
        'qdoba': ('Qdoba', 'Food & Dining', 'Fast Food'),
        'panda express': ('Panda Express', 'Food & Dining', 'Fast Food'),
        'subway': ('Subway', 'Food & Dining', 'Fast Food'),
        'taco bell': ('Taco Bell', 'Food & Dining', 'Fast Food'),
        'domino': ("Domino's Pizza", 'Food & Dining', 'Fast Food'),
        'starbucks': ('Starbucks', 'Food & Dining', 'Coffee & Tea'),
        'dunkin': ("Dunkin'", 'Food & Dining', 'Coffee & Tea'),
        'harpers': ("Harper's Restaurant", 'Food & Dining', 'Restaurants'),
        'curry house': ('Curry House', 'Food & Dining', 'Restaurants'),
        'kroger': ('Kroger', 'Food & Dining', 'Groceries'),
        'meijer': ('Meijer', 'Food & Dining', 'Groceries'),
        'walmart': ('Walmart', 'Shopping', 'Department Stores'),
        'target': ('Target', 'Shopping', 'Department Stores'),
        'costco': ('Costco', 'Shopping', 'Department Stores'),
        'uber': ('Uber', 'Transportation', 'Rideshare'),
        'lyft': ('Lyft', 'Transportation', 'Rideshare'),
        'shell': ('Shell', 'Transportation', 'Gas & Fuel'),
        'marathon': ('Marathon', 'Transportation', 'Gas & Fuel'),
        'speedway': ('Speedway', 'Transportation', 'Gas & Fuel'),
        'bp': ('BP', 'Transportation', 'Gas & Fuel'),
        'michigan flyer': ('Michigan Flyer', 'Transportation', 'Public Transit'),
        'amtrak': ('Amtrak', 'Transportation', 'Public Transit'),
        'netflix': ('Netflix', 'Entertainment & Fun', 'Streaming & Digital'),
        'hulu': ('Hulu', 'Entertainment & Fun', 'Streaming & Digital'),
        'spotify': ('Spotify', 'Entertainment & Fun', 'Streaming & Digital'),
        'disney+': ('Disney+', 'Entertainment & Fun', 'Streaming & Digital'),
        'patreon': ('Patreon', 'Entertainment & Fun', 'Streaming & Digital'),
        'medium': ('Medium', 'Subscriptions', 'News & Media'),
        'amazon': ('Amazon', 'Shopping', 'Online Shopping'),
        'best buy': ('Best Buy', 'Shopping', 'Electronics'),
        'bestbuy': ('Best Buy', 'Shopping', 'Electronics'),
        'claude.ai': ('Claude.ai', 'Subscriptions', 'Software & Apps'),
        'anthropic': ('Anthropic', 'Subscriptions', 'Software & Apps'),
        'mint mobile': ('Mint Mobile', 'Bills & Utilities', 'Phone & Internet'),
        'verizon': ('Verizon', 'Bills & Utilities', 'Phone & Internet'),
        'cvs': ('CVS Pharmacy', 'Health & Wellness', 'Pharmacy'),
        'walgreens': ('Walgreens', 'Health & Wellness', 'Pharmacy'),
        'trust medical': ('Trust Medical', 'Health & Wellness', 'Medical'),
        'skyvue': ('Skyvue (Rent)', 'Bills & Utilities', 'Rent & Housing'),
        'conrads': ("Conrad's", 'Shopping', 'Convenience Stores'),
        'oades': ("Oade's Party Store", 'Shopping', 'Convenience Stores'),
        '7-eleven': ('7-Eleven', 'Shopping', 'Convenience Stores'),
        'dave and buster': ("Dave & Buster's", 'Entertainment & Fun', 'Arcades & Gaming'),
        'dave & buster': ("Dave & Buster's", 'Entertainment & Fun', 'Arcades & Gaming'),
        'round1': ('Round1', 'Entertainment & Fun', 'Arcades & Gaming'),
        'main event': ('Main Event', 'Entertainment & Fun', 'Arcades & Gaming'),
        'arcade': ('Arcade', 'Entertainment & Fun', 'Arcades & Gaming'),
        'top golf': ('TopGolf', 'Entertainment & Fun', 'Arcades & Gaming'),
        'topgolf': ('TopGolf', 'Entertainment & Fun', 'Arcades & Gaming'),
        'sky zone': ('Sky Zone', 'Entertainment & Fun', 'Arcades & Gaming'),
        'escape room': ('Escape Room', 'Entertainment & Fun', 'Arcades & Gaming'),
    }
    
    @classmethod
    def categorize(cls, description: str) -> Tuple[str, str, str]:
        desc_lower = description.lower()
        
        for pattern, (merchant, category, subcategory) in cls.KNOWN_MERCHANTS.items():
            if pattern in desc_lower:
                return category, subcategory, merchant
        
        best_match = None
        best_score = 0
        
        for category, cat_data in cls.CATEGORY_RULES.items():
            for subcategory, sub_data in cat_data['subcategories'].items():
                score = 0
                for keyword in sub_data['keywords']:
                    if keyword in desc_lower:
                        score += len(keyword)
                for indicator in sub_data.get('indicators', []):
                    if indicator in desc_lower:
                        score += len(indicator) * 0.5
                if score > best_score:
                    best_score = score
                    best_match = (category, subcategory)
        
        if best_match:
            merchant = cls._extract_merchant(description)
            return best_match[0], best_match[1], merchant
        
        merchant = cls._extract_merchant(description)
        return 'Other', 'Uncategorized', merchant
    
    @classmethod
    def _extract_merchant(cls, description: str) -> str:
        merchant = description
        prefixes = [r'Withdrawal Debit Card', r'Withdrawal POS', r'Recurring Withdrawal',
                    r'Withdrawal ACH', r'Deposit', r'Card Nbr\. Ending:.*',
                    r'#\d+', r'\d{10,}', r'TYPE:.*', r'ID:.*', r'DATA:.*',
                    r'PENDING\.', r'pending\.', r'Pending ']
        for pattern in prefixes:
            merchant = re.sub(pattern, '', merchant, flags=re.IGNORECASE)
        merchant = ' '.join(merchant.split())
        if merchant:
            words = merchant.split()
            cleaned = [word.title() if word.isupper() and len(word) > 2 else word for word in words]
            merchant = ' '.join(cleaned)
        return merchant[:40] if merchant else 'Unknown'
    
    @classmethod
    def is_recurring(cls, description: str) -> bool:
        desc_lower = description.lower()
        return any(ind in desc_lower for ind in ['recurring', 'subscription', 'monthly', 'annual', 'autopay'])


class MSUFCUStatementParser:
    ACCOUNT_PATTERNS = [
        (r'SPARTAN SAVER\s*-\s*(\d+)', 'SPARTAN SAVER', 'savings'),
        (r'SAVINGS BUILDER\s*-\s*(\d+)', 'SAVINGS BUILDER', 'savings'),
        (r'TOTALLY GREEN CHECKING\s*-\s*(\d+)', 'TOTALLY GREEN CHECKING', 'checking'),
        (r'MONEY MARKET\s*-\s*(\d+)', 'MONEY MARKET', 'savings'),
        (r'CERTIFICATE\s*-\s*(\d+)', 'CERTIFICATE', 'cd'),
    ]
    
    def __init__(self, pdf_path: str):
        self.pdf_path = pdf_path
        self.raw_text = ""
        self.pages = []
        
    def extract_text(self) -> str:
        with pdfplumber.open(self.pdf_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    self.pages.append(text)
                    self.raw_text += text + "\n\n"
        return self.raw_text
    
    def parse(self) -> BankStatement:
        if not self.raw_text:
            self.extract_text()
        
        header = self._parse_header()
        statement = BankStatement(
            statement_period_start=header.get('period_start', ''),
            statement_period_end=header.get('period_end', ''),
            account_number=header.get('account_number', ''),
            customer_name=header.get('customer_name', ''),
            customer_address=header.get('customer_address', ''),
            bank_name='MSUFCU - MSU Federal Credit Union'
        )
        
        sections = self._find_account_sections()
        for acc_id, name, acc_type, start, end in sections:
            section_text = self.raw_text[start:end]
            account = self._parse_account_section(section_text, name, acc_id, acc_type)
            statement.accounts.append(account)
        
        ytd_match = re.search(r'YEAR-TO-DATE SUMMARIES\s+Dividends Paid\s+([\d.]+)', self.raw_text)
        if ytd_match:
            statement.year_to_date_dividends = float(ytd_match.group(1))
        
        return statement
    
    def _parse_header(self) -> Dict[str, str]:
        info = {}
        period_match = re.search(
            r'((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d+\s+\d{4})\s+to\s+'
            r'((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d+\s+\d{4})',
            self.raw_text
        )
        if period_match:
            info['period_start'] = period_match.group(1)
            info['period_end'] = period_match.group(2)
        acct_match = re.search(r'Account Number:\s*(\d+)', self.raw_text)
        if acct_match:
            info['account_number'] = acct_match.group(1)
        name_match = re.search(r'1-800-MSU-4YOU\s+([A-Z][A-Z\s]+)\s+\d+', self.raw_text)
        if name_match:
            info['customer_name'] = name_match.group(1).strip()
        return info
    
    def _find_account_sections(self) -> List[Tuple[str, str, str, int, int]]:
        sections = []
        for pattern, name, acc_type in self.ACCOUNT_PATTERNS:
            for match in re.finditer(pattern, self.raw_text):
                account_id = match.group(1)
                start_pos = match.start()
                sections.append((account_id, name, acc_type, start_pos, None))
        sections.sort(key=lambda x: x[3])
        result = []
        for i, (acc_id, name, acc_type, start, _) in enumerate(sections):
            if i < len(sections) - 1:
                end = sections[i + 1][3]
            else:
                ytd_match = re.search(r'YEAR-TO-DATE SUMMARIES', self.raw_text[start:])
                end = start + ytd_match.start() if ytd_match else len(self.raw_text)
            result.append((acc_id, name, acc_type, start, end))
        return result
    
    def _parse_account_section(self, section_text: str, name: str, acc_id: str, acc_type: str) -> Account:
        account = Account(name=name, account_id=acc_id, account_type=acc_type)
        div_match = re.search(r'Dividends Earned YTD:\s*\$?([\d,]+\.?\d*)', section_text)
        if div_match:
            account.dividends_ytd = float(div_match.group(1).replace(',', ''))
        apy_match = re.search(r'Annual Percentage Yield Earned\s*([\d.]+)%', section_text)
        if apy_match:
            account.apy = float(apy_match.group(1))
        account.transactions = self._parse_transactions(section_text)
        for trans in account.transactions:
            if 'Balance Forward' in trans.description:
                account.opening_balance = trans.balance
            if 'Ending Balance' in trans.description:
                account.closing_balance = trans.balance
        if account.closing_balance == 0 and account.transactions:
            account.closing_balance = account.transactions[-1].balance
        return account
    
    def _parse_transactions(self, text: str) -> List[Transaction]:
        transactions = []
        lines = text.split('\n')
        trans_pattern = re.compile(r'^(\d{2}-\d{2})\s+(?:(\d{2}-\d{2})\s+)?(-?[\d,]+\.?\d*)\s+([\d,]+\.?\d*)\s+(.+)$')
        balance_pattern = re.compile(r'^(\d{2}-\d{2})\s+([\d,]+\.?\d*)\s+(Balance Forward|Ending Balance)$')
        
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            if not line:
                i += 1
                continue
            
            balance_match = balance_pattern.match(line)
            if balance_match:
                trans = Transaction(
                    post_date=balance_match.group(1), trans_date=None, amount=0.0,
                    balance=float(balance_match.group(2).replace(',', '')),
                    description=balance_match.group(3)
                )
                transactions.append(trans)
                i += 1
                continue
            
            trans_match = trans_pattern.match(line)
            if trans_match:
                amount = float(trans_match.group(3).replace(',', ''))
                description = trans_match.group(5)
                j = i + 1
                while j < len(lines) and lines[j].strip() and not re.match(r'^\d{2}-\d{2}', lines[j].strip()):
                    if 'Card Nbr' not in lines[j]:
                        description += ' ' + lines[j].strip()
                    j += 1
                category, subcategory, merchant = SmartCategorizer.categorize(description)
                trans = Transaction(
                    post_date=trans_match.group(1), trans_date=trans_match.group(2),
                    amount=amount, balance=float(trans_match.group(4).replace(',', '')),
                    description=description.strip(), category=category,
                    subcategory=subcategory, merchant=merchant,
                    is_recurring=SmartCategorizer.is_recurring(description)
                )
                transactions.append(trans)
                i = j
                continue
            i += 1
        return transactions


class StatementAnalyzer:
    def __init__(self, statement: BankStatement):
        self.statement = statement
        self.all_transactions = [t for a in statement.accounts for t in a.transactions if t.amount != 0]
    
    def get_spending_by_category(self) -> Dict[str, float]:
        spending = {}
        for t in self.all_transactions:
            if t.amount < 0 and t.category not in ['Financial', 'Other']:
                spending[t.category] = spending.get(t.category, 0) + abs(t.amount)
        return dict(sorted(spending.items(), key=lambda x: x[1], reverse=True))
    
    def get_spending_by_subcategory(self) -> Dict[str, float]:
        spending = {}
        for t in self.all_transactions:
            if t.amount < 0 and t.category not in ['Financial']:
                key = f"{t.category}: {t.subcategory}" if t.subcategory else t.category
                spending[key] = spending.get(key, 0) + abs(t.amount)
        return dict(sorted(spending.items(), key=lambda x: x[1], reverse=True))
    
    def get_spending_by_merchant(self, top_n: int = 10) -> Dict[str, float]:
        spending = {}
        for t in self.all_transactions:
            if t.amount < 0 and t.category not in ['Financial']:
                spending[t.merchant or 'Unknown'] = spending.get(t.merchant or 'Unknown', 0) + abs(t.amount)
        return dict(list(sorted(spending.items(), key=lambda x: x[1], reverse=True))[:top_n])
    
    def get_total_expenses(self) -> float:
        return sum(abs(t.amount) for t in self.all_transactions if t.amount < 0 and t.category not in ['Financial'])
    
    def get_total_income(self) -> float:
        return sum(t.amount for t in self.all_transactions if t.amount > 0 and t.category != 'Financial')
    
    def get_subscriptions(self) -> List[Dict]:
        subs, seen = [], set()
        for t in self.all_transactions:
            if t.category == 'Subscriptions' or t.is_recurring or t.subcategory == 'Streaming & Digital':
                key = t.merchant.lower()
                if key not in seen:
                    subs.append({'merchant': t.merchant, 'amount': abs(t.amount), 'date': t.post_date, 'category': t.subcategory})
                    seen.add(key)
        return subs
    
    def get_daily_spending(self) -> Dict[str, float]:
        daily = {}
        for t in self.all_transactions:
            if t.amount < 0:
                daily[t.post_date] = daily.get(t.post_date, 0) + abs(t.amount)
        return dict(sorted(daily.items()))
    
    def get_entertainment_spending(self) -> Dict[str, float]:
        spending = {}
        for t in self.all_transactions:
            if t.amount < 0 and t.category == 'Entertainment & Fun':
                spending[t.subcategory or 'Other Fun'] = spending.get(t.subcategory or 'Other Fun', 0) + abs(t.amount)
        return dict(sorted(spending.items(), key=lambda x: x[1], reverse=True))


class ModernBankAnalyzer(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Smart Bank Statement Analyzer")
        self.geometry("1400x900")
        self.minsize(1200, 800)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.statement = None
        self.analyzer = None
        self.current_file = None
        self._create_sidebar()
        self._create_main_content()
        
    def _create_sidebar(self):
        sidebar = ctk.CTkFrame(self, width=280, corner_radius=0, fg_color=COLORS['primary'])
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_rowconfigure(10, weight=1)
        
        title_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        title_frame.grid(row=0, column=0, padx=20, pady=(30, 10), sticky="ew")
        ctk.CTkLabel(title_frame, text="💰 Bank Analyzer", font=ctk.CTkFont(size=24, weight="bold"), text_color="white").pack()
        ctk.CTkLabel(title_frame, text="Smart Financial Insights", font=ctk.CTkFont(size=12), text_color="#B3D4FC").pack()
        
        ctk.CTkFrame(sidebar, height=2, fg_color="#5B9CF6").grid(row=1, column=0, padx=20, pady=20, sticky="ew")
        
        self.open_btn = ctk.CTkButton(sidebar, text="📂  Open PDF Statement", font=ctk.CTkFont(size=14, weight="bold"),
            height=50, corner_radius=10, fg_color="white", text_color=COLORS['primary'],
            hover_color="#E8F0FE", command=self.open_file)
        self.open_btn.grid(row=2, column=0, padx=20, pady=10, sticky="ew")
        
        self.file_info = ctk.CTkLabel(sidebar, text="No file loaded", font=ctk.CTkFont(size=11),
            text_color="#B3D4FC", wraplength=240)
        self.file_info.grid(row=3, column=0, padx=20, pady=(0, 20))
        
        ctk.CTkLabel(sidebar, text="VIEWS", font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#B3D4FC").grid(row=4, column=0, padx=20, pady=(10, 5), sticky="w")
        
        self.nav_buttons = {}
        nav_items = [("📊", "Overview", "overview"), ("💳", "Transactions", "transactions"),
                     ("📈", "Charts", "charts"), ("🎯", "Categories", "categories"), ("📋", "Details", "details")]
        
        for i, (icon, label, view) in enumerate(nav_items):
            btn = ctk.CTkButton(sidebar, text=f"{icon}  {label}", font=ctk.CTkFont(size=13), height=40,
                corner_radius=8, fg_color="transparent", text_color="white", hover_color="#5B9CF6",
                anchor="w", command=lambda v=view: self.show_view(v))
            btn.grid(row=5+i, column=0, padx=15, pady=3, sticky="ew")
            self.nav_buttons[view] = btn
        
        ctk.CTkFrame(sidebar, fg_color="transparent").grid(row=10, column=0, sticky="nsew")
        
        ctk.CTkLabel(sidebar, text="EXPORT", font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#B3D4FC").grid(row=11, column=0, padx=20, pady=(10, 5), sticky="w")
        
        export_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        export_frame.grid(row=12, column=0, padx=15, pady=(0, 30), sticky="ew")
        export_frame.grid_columnconfigure((0, 1), weight=1)
        
        ctk.CTkButton(export_frame, text="📄 CSV", font=ctk.CTkFont(size=12), height=35, corner_radius=8,
            fg_color="#5B9CF6", hover_color="#7BB3FC", command=self.export_csv).grid(row=0, column=0, padx=(0, 5), sticky="ew")
        ctk.CTkButton(export_frame, text="📋 JSON", font=ctk.CTkFont(size=12), height=35, corner_radius=8,
            fg_color="#5B9CF6", hover_color="#7BB3FC", command=self.export_json).grid(row=0, column=1, padx=(5, 0), sticky="ew")
        
    def _create_main_content(self):
        self.main_frame = ctk.CTkFrame(self, fg_color=COLORS['background'], corner_radius=0)
        self.main_frame.grid(row=0, column=1, sticky="nsew")
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(0, weight=1)
        self.views = {}
        for name in ['overview', 'transactions', 'charts', 'categories', 'details']:
            self.views[name] = ctk.CTkScrollableFrame(self.main_frame, fg_color="transparent")
        self._show_welcome()
        
    def _show_welcome(self):
        for view in self.views.values():
            view.grid_forget()
        
        welcome = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        welcome.grid(row=0, column=0, sticky="nsew")
        welcome.grid_columnconfigure(0, weight=1)
        welcome.grid_rowconfigure(0, weight=1)
        
        content = ctk.CTkFrame(welcome, fg_color="white", corner_radius=20)
        content.place(relx=0.5, rely=0.5, anchor="center")
        
        ctk.CTkLabel(content, text="📊", font=ctk.CTkFont(size=80)).pack(padx=60, pady=(40, 10))
        ctk.CTkLabel(content, text="Welcome to Smart Bank Analyzer", font=ctk.CTkFont(size=28, weight="bold"),
            text_color=COLORS['text']).pack(pady=10)
        ctk.CTkLabel(content, text="Upload your bank statement PDF to get started.\nGet intelligent insights about your spending habits.",
            font=ctk.CTkFont(size=14), text_color=COLORS['text_secondary'], justify="center").pack(pady=10)
        
        features = ctk.CTkFrame(content, fg_color="transparent")
        features.pack(pady=20)
        
        for icon_txt, title_txt, desc_txt in [
            ("🧠", "Smart Categorization", "AI-powered recognition of new merchants"),
            ("🎮", "Entertainment Tracking", "Arcades, restaurants, and fun activities"),
            ("📈", "Visual Analytics", "Beautiful charts and spending insights")]:
            row = ctk.CTkFrame(features, fg_color=COLORS['background'], corner_radius=10)
            row.pack(fill="x", pady=5, padx=20)
            ctk.CTkLabel(row, text=icon_txt, font=ctk.CTkFont(size=24)).pack(side="left", padx=15, pady=10)
            text_frame = ctk.CTkFrame(row, fg_color="transparent")
            text_frame.pack(side="left", fill="x", expand=True, pady=10)
            ctk.CTkLabel(text_frame, text=title_txt, font=ctk.CTkFont(size=14, weight="bold"), text_color=COLORS['text']).pack(anchor="w")
            ctk.CTkLabel(text_frame, text=desc_txt, font=ctk.CTkFont(size=12), text_color=COLORS['text_secondary']).pack(anchor="w")
        
        ctk.CTkButton(content, text="📂  Open PDF Statement", font=ctk.CTkFont(size=16, weight="bold"),
            height=50, width=250, corner_radius=25, fg_color=COLORS['primary'],
            hover_color=COLORS['primary_hover'], command=self.open_file).pack(pady=(20, 40))
        
        self.welcome_frame = welcome
        
    def show_view(self, view_name: str):
        if not self.statement:
            return
        if hasattr(self, 'welcome_frame'):
            self.welcome_frame.grid_forget()
        for name, btn in self.nav_buttons.items():
            btn.configure(fg_color="#5B9CF6" if name == view_name else "transparent")
        for v in self.views.values():
            v.grid_forget()
        if view_name in self.views:
            self.views[view_name].grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
            
    def open_file(self):
        filepath = filedialog.askopenfilename(title="Select Bank Statement PDF",
            filetypes=[('PDF files', '*.pdf'), ('All files', '*.*')])
        if filepath:
            self.current_file = filepath
            self.file_info.configure(text=f"Loading: {os.path.basename(filepath)}...")
            threading.Thread(target=self._process_pdf, args=(filepath,)).start()
            
    def _process_pdf(self, filepath: str):
        try:
            parser = MSUFCUStatementParser(filepath)
            self.statement = parser.parse()
            self.analyzer = StatementAnalyzer(self.statement)
            self.after(0, self._update_ui)
        except Exception as e:
            self.after(0, lambda: self._show_error(str(e)))
            
    def _update_ui(self):
        self.file_info.configure(text=f"✓ {os.path.basename(self.current_file)}")
        self._populate_overview()
        self._populate_transactions()
        self._populate_charts()
        self._populate_categories()
        self._populate_details()
        self.show_view('overview')
        
    def _populate_overview(self):
        view = self.views['overview']
        for widget in view.winfo_children():
            widget.destroy()
        
        header = ctk.CTkFrame(view, fg_color="white", corner_radius=15)
        header.pack(fill="x", pady=(0, 20))
        period = f"{self.statement.statement_period_start} - {self.statement.statement_period_end}"
        ctk.CTkLabel(header, text=f"📅 Statement Period: {period}", font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COLORS['text']).pack(padx=20, pady=15)
        
        total_balance = self.statement.total_balance
        total_expenses = self.analyzer.get_total_expenses()
        total_income = self.analyzer.get_total_income()
        sub_total = sum(s['amount'] for s in self.analyzer.get_subscriptions())
        
        for icon, label, value, color in [
            ("💰", "Total Balance", f"${total_balance:,.2f}", COLORS['success']),
            ("💸", "Total Spending", f"${total_expenses:,.2f}", COLORS['danger']),
            ("💵", "Total Income", f"${total_income:,.2f}", COLORS['primary']),
            ("🔄", "Subscriptions", f"${sub_total:,.2f}/mo", COLORS['accent1'])]:
            card = ctk.CTkFrame(view, fg_color="white", corner_radius=15)
            card.pack(fill="x", pady=5)
            inner = ctk.CTkFrame(card, fg_color="transparent")
            inner.pack(fill="x", padx=20, pady=15)
            left = ctk.CTkFrame(inner, fg_color="transparent")
            left.pack(side="left")
            ctk.CTkLabel(left, text=icon, font=ctk.CTkFont(size=30)).pack(anchor="w")
            ctk.CTkLabel(left, text=label, font=ctk.CTkFont(size=12), text_color=COLORS['text_secondary']).pack(anchor="w")
            ctk.CTkLabel(inner, text=value, font=ctk.CTkFont(size=24, weight="bold"), text_color=color).pack(side="right")
        
        cat_card = ctk.CTkFrame(view, fg_color="white", corner_radius=15)
        cat_card.pack(fill="x", pady=(20, 10))
        ctk.CTkLabel(cat_card, text="📊 Top Spending Categories", font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COLORS['text']).pack(anchor="w", padx=20, pady=(15, 10))
        
        categories = self.analyzer.get_spending_by_category()
        max_val = max(categories.values()) if categories else 1
        colors = [COLORS['primary'], COLORS['success'], COLORS['warning'], COLORS['accent1'], COLORS['accent2'], COLORS['accent3']]
        
        for i, (cat, amount) in enumerate(list(categories.items())[:6]):
            row = ctk.CTkFrame(cat_card, fg_color="transparent")
            row.pack(fill="x", padx=20, pady=5)
            ctk.CTkLabel(row, text=cat, font=ctk.CTkFont(size=13), text_color=COLORS['text']).pack(side="left")
            ctk.CTkLabel(row, text=f"${amount:,.2f}", font=ctk.CTkFont(size=13, weight="bold"),
                text_color=colors[i % len(colors)]).pack(side="right")
            bar_frame = ctk.CTkFrame(cat_card, fg_color=COLORS['border'], height=8, corner_radius=4)
            bar_frame.pack(fill="x", padx=20, pady=(0, 10))
            pct = amount / max_val
            bar = ctk.CTkFrame(bar_frame, fg_color=colors[i % len(colors)], height=8, corner_radius=4)
            bar.place(relwidth=pct)
        
        ctk.CTkFrame(cat_card, fg_color="transparent", height=15).pack()
        
        merch_card = ctk.CTkFrame(view, fg_color="white", corner_radius=15)
        merch_card.pack(fill="x", pady=10)
        ctk.CTkLabel(merch_card, text="🏪 Top Merchants", font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COLORS['text']).pack(anchor="w", padx=20, pady=(15, 10))
        
        for i, (merchant, amount) in enumerate(self.analyzer.get_spending_by_merchant(8).items()):
            row = ctk.CTkFrame(merch_card, fg_color="transparent")
            row.pack(fill="x", padx=20, pady=5)
            ctk.CTkLabel(row, text=f"{i+1}. {merchant}", font=ctk.CTkFont(size=13), text_color=COLORS['text']).pack(side="left")
            ctk.CTkLabel(row, text=f"${amount:,.2f}", font=ctk.CTkFont(size=13, weight="bold"),
                text_color=COLORS['text']).pack(side="right")
        ctk.CTkFrame(merch_card, fg_color="transparent", height=15).pack()
        
    def _populate_transactions(self):
        view = self.views['transactions']
        for widget in view.winfo_children():
            widget.destroy()
        
        filter_frame = ctk.CTkFrame(view, fg_color="white", corner_radius=10)
        filter_frame.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(filter_frame, text="Filter by Category:", font=ctk.CTkFont(size=13)).pack(side="left", padx=15, pady=10)
        
        categories = ['All'] + list(set(t.category for t in self.analyzer.all_transactions))
        self.category_var = ctk.StringVar(value="All")
        ctk.CTkOptionMenu(filter_frame, variable=self.category_var, values=sorted(categories),
            command=self._filter_transactions, width=200).pack(side="left", padx=10, pady=10)
        
        self.trans_container = ctk.CTkFrame(view, fg_color="transparent")
        self.trans_container.pack(fill="both", expand=True)
        self._render_transactions()
        
    def _filter_transactions(self, value=None):
        self._render_transactions()
        
    def _render_transactions(self):
        for widget in self.trans_container.winfo_children():
            widget.destroy()
        selected = self.category_var.get() if hasattr(self, 'category_var') else "All"
        
        for trans in self.analyzer.all_transactions:
            if selected != "All" and trans.category != selected:
                continue
            row = ctk.CTkFrame(self.trans_container, fg_color="white", corner_radius=10)
            row.pack(fill="x", pady=3)
            inner = ctk.CTkFrame(row, fg_color="transparent")
            inner.pack(fill="x", padx=15, pady=10)
            left = ctk.CTkFrame(inner, fg_color="transparent")
            left.pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(left, text=trans.merchant[:35], font=ctk.CTkFont(size=13, weight="bold"),
                text_color=COLORS['text']).pack(anchor="w")
            ctk.CTkLabel(left, text=f"{trans.category} • {trans.subcategory}", font=ctk.CTkFont(size=11),
                text_color=COLORS['text_secondary']).pack(anchor="w")
            right = ctk.CTkFrame(inner, fg_color="transparent")
            right.pack(side="right")
            amount_color = COLORS['success'] if trans.amount > 0 else COLORS['danger']
            ctk.CTkLabel(right, text=f"${trans.amount:+,.2f}", font=ctk.CTkFont(size=14, weight="bold"),
                text_color=amount_color).pack(anchor="e")
            ctk.CTkLabel(right, text=trans.post_date, font=ctk.CTkFont(size=11),
                text_color=COLORS['text_secondary']).pack(anchor="e")
            
    def _populate_charts(self):
        view = self.views['charts']
        for widget in view.winfo_children():
            widget.destroy()
        
        fig = Figure(figsize=(12, 10), dpi=100, facecolor='white')
        
        ax1 = fig.add_subplot(2, 2, 1)
        categories = self.analyzer.get_spending_by_category()
        if categories:
            threshold = sum(categories.values()) * 0.03
            main_cats = {k: v for k, v in categories.items() if v >= threshold}
            other = sum(v for k, v in categories.items() if v < threshold)
            if other > 0:
                main_cats['Other'] = main_cats.get('Other', 0) + other
            colors = plt.cm.Set3(range(len(main_cats)))
            ax1.pie(main_cats.values(), labels=main_cats.keys(), autopct='%1.1f%%', colors=colors, startangle=90)
            ax1.set_title('Spending by Category', fontweight='bold', pad=10)
        
        ax2 = fig.add_subplot(2, 2, 2)
        merchants = self.analyzer.get_spending_by_merchant(8)
        if merchants:
            names = list(merchants.keys())
            amounts = list(merchants.values())
            colors = plt.cm.Blues([0.3 + x/max(amounts)*0.7 for x in amounts])
            ax2.barh(range(len(names)), amounts, color=colors)
            ax2.set_yticks(range(len(names)))
            ax2.set_yticklabels([n[:20] for n in names], fontsize=9)
            ax2.set_xlabel('Amount ($)')
            ax2.set_title('Top Merchants', fontweight='bold', pad=10)
            ax2.invert_yaxis()
        
        ax3 = fig.add_subplot(2, 2, 3)
        daily = self.analyzer.get_daily_spending()
        if daily:
            dates = list(daily.keys())
            amounts = list(daily.values())
            ax3.fill_between(range(len(dates)), amounts, alpha=0.3, color='#3B82F6')
            ax3.plot(range(len(dates)), amounts, 'o-', color='#3B82F6', markersize=4)
            step = max(1, len(dates)//8)
            ax3.set_xticks(range(0, len(dates), step))
            ax3.set_xticklabels([dates[i] for i in range(0, len(dates), step)], rotation=45, ha='right', fontsize=8)
            ax3.set_ylabel('Amount ($)')
            ax3.set_title('Daily Spending', fontweight='bold', pad=10)
            avg = sum(amounts) / len(amounts)
            ax3.axhline(y=avg, color='#EF4444', linestyle='--', label=f'Avg: ${avg:.2f}')
            ax3.legend()
        
        ax4 = fig.add_subplot(2, 2, 4)
        entertainment = self.analyzer.get_entertainment_spending()
        if entertainment:
            names = list(entertainment.keys())
            amounts = list(entertainment.values())
            colors = plt.cm.Purples([0.3 + i/len(names)*0.7 for i in range(len(names))])
            ax4.bar(range(len(names)), amounts, color=colors)
            ax4.set_xticks(range(len(names)))
            ax4.set_xticklabels(names, rotation=45, ha='right', fontsize=8)
            ax4.set_ylabel('Amount ($)')
            ax4.set_title('Entertainment & Fun Breakdown', fontweight='bold', pad=10)
        else:
            ax4.text(0.5, 0.5, 'No entertainment spending found', ha='center', va='center',
                transform=ax4.transAxes, fontsize=12, color='gray')
            ax4.set_title('Entertainment & Fun Breakdown', fontweight='bold', pad=10)
        
        fig.tight_layout(pad=3)
        
        chart_frame = ctk.CTkFrame(view, fg_color="white", corner_radius=15)
        chart_frame.pack(fill="both", expand=True, pady=10)
        canvas = FigureCanvasTkAgg(fig, chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)
        
    def _populate_categories(self):
        view = self.views['categories']
        for widget in view.winfo_children():
            widget.destroy()
        
        ctk.CTkLabel(view, text="🎯 Detailed Category Breakdown", font=ctk.CTkFont(size=20, weight="bold"),
            text_color=COLORS['text']).pack(anchor="w", pady=(0, 20))
        
        spending = self.analyzer.get_spending_by_subcategory()
        total = sum(spending.values())
        
        for cat_sub, amount in spending.items():
            pct = (amount / total * 100) if total > 0 else 0
            card = ctk.CTkFrame(view, fg_color="white", corner_radius=10)
            card.pack(fill="x", pady=5)
            inner = ctk.CTkFrame(card, fg_color="transparent")
            inner.pack(fill="x", padx=20, pady=15)
            ctk.CTkLabel(inner, text=cat_sub, font=ctk.CTkFont(size=14), text_color=COLORS['text']).pack(side="left")
            right = ctk.CTkFrame(inner, fg_color="transparent")
            right.pack(side="right")
            ctk.CTkLabel(right, text=f"${amount:,.2f}", font=ctk.CTkFont(size=14, weight="bold"),
                text_color=COLORS['primary']).pack(side="left", padx=(0, 15))
            ctk.CTkLabel(right, text=f"{pct:.1f}%", font=ctk.CTkFont(size=12),
                text_color=COLORS['text_secondary']).pack(side="left")
        
    def _populate_details(self):
        view = self.views['details']
        for widget in view.winfo_children():
            widget.destroy()
        s = self.statement
        
        info_card = ctk.CTkFrame(view, fg_color="white", corner_radius=15)
        info_card.pack(fill="x", pady=(0, 20))
        ctk.CTkLabel(info_card, text="📋 Statement Information", font=ctk.CTkFont(size=18, weight="bold"),
            text_color=COLORS['text']).pack(anchor="w", padx=20, pady=(20, 10))
        
        for label, value in [("Period", f"{s.statement_period_start} to {s.statement_period_end}"),
                            ("Bank", s.bank_name), ("Account Number", s.account_number),
                            ("Customer", s.customer_name), ("YTD Dividends", f"${s.year_to_date_dividends:,.2f}")]:
            row = ctk.CTkFrame(info_card, fg_color="transparent")
            row.pack(fill="x", padx=20, pady=5)
            ctk.CTkLabel(row, text=label, font=ctk.CTkFont(size=13), text_color=COLORS['text_secondary']).pack(side="left")
            ctk.CTkLabel(row, text=value, font=ctk.CTkFont(size=13, weight="bold"), text_color=COLORS['text']).pack(side="right")
        ctk.CTkFrame(info_card, fg_color="transparent", height=15).pack()
        
        for account in s.accounts:
            acc_card = ctk.CTkFrame(view, fg_color="white", corner_radius=15)
            acc_card.pack(fill="x", pady=10)
            ctk.CTkLabel(acc_card, text=f"🏦 {account.name}", font=ctk.CTkFont(size=16, weight="bold"),
                text_color=COLORS['text']).pack(anchor="w", padx=20, pady=(20, 10))
            ctk.CTkLabel(acc_card, text=f"Account ID: {account.account_id} • Type: {account.account_type.capitalize()}",
                font=ctk.CTkFont(size=12), text_color=COLORS['text_secondary']).pack(anchor="w", padx=20, pady=(0, 10))
            
            balance_frame = ctk.CTkFrame(acc_card, fg_color=COLORS['background'], corner_radius=10)
            balance_frame.pack(fill="x", padx=20, pady=10)
            balance_frame.grid_columnconfigure((0, 1, 2), weight=1)
            
            for col, (lbl, val, clr) in enumerate([
                ("Opening", f"${account.opening_balance:,.2f}", COLORS['text']),
                ("Closing", f"${account.closing_balance:,.2f}", COLORS['text']),
                ("Change", f"${account.net_change:+,.2f}", COLORS['success'] if account.net_change >= 0 else COLORS['danger'])]):
                frame = ctk.CTkFrame(balance_frame, fg_color="transparent")
                frame.grid(row=0, column=col, padx=15, pady=15)
                ctk.CTkLabel(frame, text=lbl, font=ctk.CTkFont(size=11), text_color=COLORS['text_secondary']).pack()
                ctk.CTkLabel(frame, text=val, font=ctk.CTkFont(size=16, weight="bold"), text_color=clr).pack()
            
            if account.apy:
                ctk.CTkLabel(acc_card, text=f"APY: {account.apy}% • Dividends YTD: ${account.dividends_ytd:,.2f}",
                    font=ctk.CTkFont(size=12), text_color=COLORS['text_secondary']).pack(anchor="w", padx=20, pady=(5, 15))
            else:
                ctk.CTkFrame(acc_card, fg_color="transparent", height=15).pack()
        
        subs = self.analyzer.get_subscriptions()
        if subs:
            sub_card = ctk.CTkFrame(view, fg_color="white", corner_radius=15)
            sub_card.pack(fill="x", pady=10)
            ctk.CTkLabel(sub_card, text="🔄 Subscriptions & Recurring", font=ctk.CTkFont(size=16, weight="bold"),
                text_color=COLORS['text']).pack(anchor="w", padx=20, pady=(20, 10))
            for item in subs:
                row = ctk.CTkFrame(sub_card, fg_color="transparent")
                row.pack(fill="x", padx=20, pady=5)
                ctk.CTkLabel(row, text=f"• {item['merchant']}", font=ctk.CTkFont(size=13),
                    text_color=COLORS['text']).pack(side="left")
                ctk.CTkLabel(row, text=f"${item['amount']:,.2f}", font=ctk.CTkFont(size=13, weight="bold"),
                    text_color=COLORS['accent1']).pack(side="right")
            total_subs = sum(s['amount'] for s in subs)
            ctk.CTkLabel(sub_card, text=f"Total Monthly: ${total_subs:,.2f}", font=ctk.CTkFont(size=14, weight="bold"),
                text_color=COLORS['primary']).pack(anchor="e", padx=20, pady=15)
    
    def export_csv(self):
        if not self.statement:
            messagebox.showwarning("Warning", "Please open a PDF file first.")
            return
        filepath = filedialog.asksaveasfilename(defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")], initialfile="transactions.csv")
        if filepath:
            self.statement.to_dataframe().to_csv(filepath, index=False)
            messagebox.showinfo("Success", f"Exported to:\n{filepath}")
            
    def export_json(self):
        if not self.statement:
            messagebox.showwarning("Warning", "Please open a PDF file first.")
            return
        filepath = filedialog.asksaveasfilename(defaultextension=".json",
            filetypes=[("JSON files", "*.json")], initialfile="statement.json")
        if filepath:
            data = {
                'period': f"{self.statement.statement_period_start} - {self.statement.statement_period_end}",
                'account_number': self.statement.account_number, 'customer': self.statement.customer_name,
                'total_balance': self.statement.total_balance, 'total_expenses': self.analyzer.get_total_expenses(),
                'spending_by_category': self.analyzer.get_spending_by_category(),
                'spending_by_subcategory': self.analyzer.get_spending_by_subcategory(),
                'top_merchants': self.analyzer.get_spending_by_merchant(),
                'subscriptions': self.analyzer.get_subscriptions(),
                'entertainment_breakdown': self.analyzer.get_entertainment_spending(),
                'ytd_dividends': self.statement.year_to_date_dividends
            }
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2)
            messagebox.showinfo("Success", f"Exported to:\n{filepath}")
    
    def _show_error(self, message: str):
        self.file_info.configure(text="Error loading file")
        messagebox.showerror("Error", f"Failed to process PDF:\n\n{message}")


def main():
    app = ModernBankAnalyzer()
    app.mainloop()


if __name__ == "__main__":
    main()
