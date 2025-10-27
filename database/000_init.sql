-- 1. Your existing Menu Items table
CREATE TABLE "menu_items" (
    "id" VARCHAR PRIMARY KEY,
    "name" VARCHAR,
    "price" INTEGER NOT NULL
);

-- 2. NEW: Promotions Table (for your promo form)
CREATE TABLE "promotions" (
    "id" SERIAL PRIMARY KEY,
    "code" VARCHAR UNIQUE NOT NULL,       -- e.g., "DISKON10"
    "discount_percent" INTEGER NOT NULL,  -- e.g., 10 for 10%
    "is_active" BOOLEAN DEFAULT TRUE,
    "created_at" TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. NEW: Orders Table (to save customer/order info)
CREATE TABLE "orders" (
    "id" SERIAL PRIMARY KEY,
    "customer_fullname" VARCHAR NOT NULL,
    "customer_phone" VARCHAR NOT NULL,
    "customer_address" TEXT,
    "status" VARCHAR(20) NOT NULL, -- e.g., 'pending', 'paid', 'cancelled'
    "subtotal_amount" INTEGER NOT NULL,
    "discount_amount" INTEGER NOT NULL DEFAULT 0,
    "net_amount" INTEGER NOT NULL,
    "promo_code_used" VARCHAR,
    "midtrans_order_id" VARCHAR UNIQUE, -- To link with Midtrans
    "created_at" TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. NEW: Order Items Table (to link orders to menu items)
CREATE TABLE "order_items" (
    "id" SERIAL PRIMARY KEY,
    "order_id" INTEGER REFERENCES "orders"("id"),
    "menu_item_id" VARCHAR REFERENCES "menu_items"("id"),
    "quantity" INTEGER NOT NULL,
    "price_at_time_of_order" INTEGER NOT NULL -- Locks in the price
);
