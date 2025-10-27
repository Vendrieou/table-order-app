MVP POS Ordering System
This is a complete Minimum Viable Product (MVP) for a web-based ordering system. It features a Python (FastAPI) backend, a PostgreSQL database, and a dynamic HTMX/Alpine.js frontend for a seamless user experience.
The system is designed to be deployed on modern cloud hosting platforms like Render or Railway.
Features
Menu Listing: Menu items are dynamically loaded from the database via HTMX.
Dynamic Cart: Add/remove items with a real-time updating cart managed by Alpine.js.
Promo Codes: Securely apply coupon codes, with validation and recalculation handled on the backend.
Multi-Step Checkout: A clean "Cart" -> "Review" -> "Pay" flow.
Database Persistence: All successful orders and their items are saved to the PostgreSQL database.
Payment Gateway: Integrated with Midtrans for payment processing.
Tech Stack
Backend: FastAPI (Python 3.10+)
Frontend: HTMX, Alpine.js, Tailwind CSS
Database: PostgreSQL (using SQLAlchemy ORM)
Payment: Midtrans
Server: Uvicorn
Database Schema (PostgreSQL)
This is the schema the application will automatically create.
-- 1. Menu Items
CREATE TABLE "menu_items" (
    "id" VARCHAR PRIMARY KEY,
    "name" VARCHAR,
    "price" INTEGER NOT NULL
);

-- 2. Promotions (for your promo form)
CREATE TABLE "promotions" (
    "id" SERIAL PRIMARY KEY,
    "code" VARCHAR UNIQUE NOT NULL,
    "discount_percent" INTEGER NOT NULL,
    "is_active" BOOLEAN DEFAULT TRUE,
    "created_at" TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Orders (to save customer/order info)
CREATE TABLE "orders" (
    "id" SERIAL PRIMARY KEY,
    "customer_fullname" VARCHAR NOT NULL,
    "customer_phone" VARCHAR NOT NULL,
    "customer_address" TEXT,
    "status" VARCHAR(20) NOT NULL,
    "subtotal_amount" INTEGER NOT NULL,
    "discount_amount" INTEGER NOT NULL DEFAULT 0,
    "net_amount" INTEGER NOT NULL,
    "promo_code_used" VARCHAR,
    "midtrans_order_id" VARCHAR UNIQUE,
    "created_at" TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. Order Items (to link orders to menu items)
CREATE TABLE "order_items" (
    "id" SERIAL PRIMARY KEY,
    "order_id" INTEGER REFERENCES "orders"("id"),
    "menu_item_id" VARCHAR REFERENCES "menu_items"("id"),
    "quantity" INTEGER NOT NULL,
    "price_at_time_of_order" INTEGER NOT NULL
);


Local Setup & Running
Clone the Repository (or Save Files):
Save all the files from this project into a new folder.
Set up PostgreSQL:
Install PostgreSQL on your machine.
Create a new user and a new database.
Example: CREATE DATABASE pos_db;
Create your Environment File:
Copy .env.example to a new file named .env.
Edit .env and fill in your values:
MIDTRANS_SECRET_KEY: Get this from your Midtrans Sandbox dashboard.
DATABASE_URL: Update this with your PostgreSQL user, password, and database name. (e.g., postgresql://myuser:mypassword@localhost:5432/pos_db)
Install Python Dependencies:
It's highly recommended to use a virtual environment:
python3 -m venv venv
source venv/bin/activate


Install all required packages:
pip install -r requirements.txt


Run the Backend Server:
uvicorn main:app --host 0.0.0.0 --port 3000

The server will start, connect to the database, and automatically create/seed the tables.
Run the Frontend:
Simply open the htmx-order-form.html file in your web browser.
IMPORTANT: Edit htmx-order-form.html and replace "YOUR_CLIENT_KEY_HERE" with your Midtrans Client Key (this is different from the secret key).
Test it!
The menu should load.
Add items to your cart.
Try applying a promo code (e.g., DISKON10).
Fill in your details and proceed to checkout.
How to Deploy (MVP)
You can deploy this application for free on a platform like Render.
Push to GitHub: Create a new GitHub repository and push all your project files (including main.py, requirements.txt, Procfile, and htmx-order-form.html). DO NOT PUSH YOUR .env FILE.
Create a Render Account: Sign up for a free account.
Create a PostgreSQL Database:
On the Render dashboard, go to "New" -> "PostgreSQL".
Give it a name and select the free plan.
Once it's created, find its "Internal Database URL" and copy it.
Create a Web Service:
Go to "New" -> "Web Service".
Connect your GitHub repository.
Render will detect the Procfile.
Set the Build Command: pip install -r requirements.txt
Set the Start Command: web: uvicorn main:app --host 0.0.0.0 --port $PORT (This should be filled automatically from the Procfile).
Add Environment Variables:
In your new Web Service settings, go to the "Environment" tab.
Add two "Secret Files":
MIDTRANS_SECRET_KEY: Paste your Midtrans Secret Key.
DATABASE_URL: Paste the "Internal Database URL" you copied from your Render PostgreSQL instance.
Deploy:
Click "Create Web Service". Render will automatically build and deploy your app.
Once it's live, you'll have a public URL for your backend.
Update Frontend URL:
You will need to update the fetch and hx-get URLs in htmx-order-form.html to point to your new live Render URL (e.g., https://my-pos-app.onrender.com/menu-items-html).
(For a true production setup, you'd have the backend serve this HTML file, but for an MVP, just updating the URLs is fine).
