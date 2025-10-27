import os
import midtransclient
from datetime import datetime
from dotenv import load_dotenv
from fastapi import FastAPI, Request, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict
from pydantic_settings import BaseSettings
from sqlalchemy import create_engine, Column, String, Integer, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import sessionmaker, DeclarativeBase, Session, relationship, Mapped, mapped_column
from typing import List, Dict, Any, Optional

# --- Configuration ---
# Load .env file
load_dotenv()

class Settings(BaseSettings):
    # Pydantic will automatically read from environment variables
    MIDTRANS_SECRET_KEY: str
    DATABASE_URL: str
    PORT: int

    class Config:
        env_file = ".env"

settings = Settings()

# --- FastAPI App Initialization ---
app = FastAPI(title="Delightful Ordering API")

# --- CORS Middleware ---
# Allow all origins for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allows all origins
    allow_credentials=True,
    allow_methods=["*"], # Allows all methods (GET, POST, etc.)
    allow_headers=["*"], # Allows all headers
)

# --- Database Setup (SQLAlchemy) ---
engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Base(DeclarativeBase):
    pass

# --- Database Models ---
class MenuItem(Base):
    __tablename__ = "menu_items"
    id: Mapped[str] = mapped_column(String, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String, index=True)
    price: Mapped[int] = mapped_column(Integer, nullable=False)
    category: Mapped[str] = mapped_column(String, index=True)
    image_url: Mapped[str] = mapped_column(String, nullable=True) # New field

class Promotion(Base):
    __tablename__ = "promotions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String, unique=True, index=True, nullable=False)
    discount_percent: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_fullname: Mapped[str] = mapped_column(String, nullable=False)
    customer_phone: Mapped[str] = mapped_column(String, nullable=False)
    customer_address: Mapped[Optional[str]] = mapped_column(Text)
    total_amount: Mapped[int] = mapped_column(Integer, nullable=False)
    discount_amount: Mapped[int] = mapped_column(Integer, default=0)
    net_amount: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String, default="pending") # e.g., pending, paid, failed
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    midtrans_order_id: Mapped[Optional[str]] = mapped_column(String, index=True)
    
    items: Mapped[List["OrderItem"]] = relationship("OrderItem", back_populates="order")

class OrderItem(Base):
    __tablename__ = "order_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    menu_item_id: Mapped[str] = mapped_column(String)
    menu_item_name: Mapped[str] = mapped_column(String)
    quantity: Mapped[int] = mapped_column(Integer)
    price_per_item: Mapped[int] = mapped_column(Integer)
    
    order: Mapped["Order"] = relationship("Order", back_populates="items")


# --- Database Seeding ---
def seed_db():
    Base.metadata.create_all(bind=engine) # Create tables if they don't exist
    
    db = SessionLocal()
    try:
        # Check if menu items are already seeded
        if db.query(MenuItem).count() == 0:
            menu_data = [
                MenuItem(id="m1", name="Espresso", price=22000, category="Coffee", image_url="https://placehold.co/600x400/a38878/ffffff?text=Espresso"),
                MenuItem(id="m2", name="Caffe Latte", price=28000, category="Coffee", image_url="https://placehold.co/600x400/a38878/ffffff?text=Caffe+Latte"),
                MenuItem(id="m3", name="Cappuccino", price=28000, category="Coffee", image_url="https://placehold.co/600x400/a38878/ffffff?text=Cappuccino"),
                MenuItem(id="m4", name="Croissant", price=20000, category="Pastry", image_url="https://placehold.co/600x400/d4a373/ffffff?text=Croissant"),
                MenuItem(id="m5", name="Pain au Chocolat", price=25000, category="Pastry", image_url="https://placehold.co/600x400/d4a373/ffffff?text=Pain+au+Chocolat"),
                MenuItem(id="m6", name="Iced Tea", price=18000, category="Beverage", image_url="https://placehold.co/600x400/f0a0a0/ffffff?text=Iced+Tea"),
            ]
            db.add_all(menu_data)
        
        # Check if promos are already seeded
        if db.query(Promotion).count() == 0:
            promo_data = [
                Promotion(code="DISKON10", discount_percent=10, is_active=True),
                Promotion(code="MAKANENAK", discount_percent=20, is_active=False),
            ]
            db.add_all(promo_data)
            
        db.commit()
    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
    finally:
        db.close()

# --- App Startup Event ---
@app.on_event("startup")
def on_startup():
    seed_db()

# --- Database Dependency ---
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- Midtrans Client ---
snap = midtransclient.Snap(
    is_production=False,
    server_key=settings.MIDTRANS_SECRET_KEY, # This is correct, use Secret Key for server-side
    client_key="YOUR_CLIENT_KEY_HERE" # This is just a placeholder, not used for server API calls
)

# --- Pydantic Schemas (Request/Response Models) ---
# Use Pydantic's model_config to set from_attributes
class ModelConfig:
    model_config = ConfigDict(from_attributes=True)

class CartItem(BaseModel):
    id: str
    name: str
    price: int
    quantity: int

    class Config(ModelConfig):
        pass

class PromoRequest(BaseModel):
    promo_code: str
    cart: Dict[str, CartItem]

class PromoResponse(BaseModel):
    valid: bool
    message: str
    discount_amount: int
    net_amount: int

class OrderRequest(BaseModel):
    fullname: str
    phone: str
    address: Optional[str] = None
    cart: Dict[str, CartItem]
    promo_code: Optional[str] = None

class OrderResponse(BaseModel):
    token: str
    order_id: int # Send back our database order ID

# --- Service Class (Controller Logic) ---

class TransactionService:
    def __init__(self, db: Session):
        self.db = db

    def _get_cart_from_db(self, cart_data: Dict[str, CartItem]) -> List[MenuItem]:
        """Fetches menu items from DB based on cart IDs."""
        item_ids = cart_data.keys()
        if not item_ids:
            return []
        items_in_db = self.db.query(MenuItem).filter(MenuItem.id.in_(item_ids)).all()
        if len(items_in_db) != len(item_ids):
            raise HTTPException(status_code=404, detail="One or more cart items not found in database.")
        return items_in_db

    def _calculate_totals(self, cart_data: Dict[str, CartItem], items_in_db: List[MenuItem]) -> int:
        """Securely calculates the subtotal based on DB prices."""
        subtotal = 0
        db_price_map = {item.id: item.price for item in items_in_db}
        for item_id, cart_item in cart_data.items():
            db_price = db_price_map.get(item_id)
            if db_price is None:
                raise HTTPException(status_code=404, detail=f"Item {item_id} price not found.")
            # IMPORTANT: Use DB price, not cart_item.price
            subtotal += db_price * cart_item.quantity
        return subtotal

    def validate_promo_code(self, promo_code: str, cart_data: Dict[str, CartItem]) -> PromoResponse:
        """Validates a promo code and returns the discount."""
        promo = self.db.query(Promotion).filter(Promotion.code == promo_code, Promotion.is_active == True).first()
        
        items_in_db = self._get_cart_from_db(cart_data)
        subtotal = self._calculate_totals(cart_data, items_in_db)

        if not promo:
            return PromoResponse(valid=False, message="Promo code not valid or expired.", discount_amount=0, net_amount=subtotal)
        
        discount_amount = (subtotal * promo.discount_percent) // 100
        net_amount = subtotal - discount_amount
        
        return PromoResponse(
            valid=True,
            message=f"Success! {promo.discount_percent}% discount applied.",
            discount_amount=discount_amount,
            net_amount=net_amount
        )

    def create_order_and_transaction(self, order_data: OrderRequest) -> OrderResponse:
        """Creates an order in the DB, then creates a Midtrans transaction."""
        
        # 1. Validate cart and calculate totals securely
        items_in_db = self._get_cart_from_db(order_data.cart)
        subtotal = self._calculate_totals(order_data.cart, items_in_db)
        
        discount_amount = 0
        net_amount = subtotal

        # 2. Re-validate promo code if provided
        if order_data.promo_code:
            promo_response = self.validate_promo_code(order_data.promo_code, order_data.cart)
            if promo_response.valid:
                discount_amount = promo_response.discount_amount
                net_amount = promo_response.net_amount
            else:
                # Fail fast if promo is invalid but was submitted
                raise HTTPException(status_code=400, detail="Invalid promo code submitted.")

        # 3. Create Order in our database
        new_order = Order(
            customer_fullname=order_data.fullname,
            customer_phone=order_data.phone,
            customer_address=order_data.address,
            total_amount=subtotal,
            discount_amount=discount_amount,
            net_amount=net_amount,
            status="pending"
        )
        self.db.add(new_order)
        self.db.commit() # Commit to get new_order.id

        # 4. Create OrderItems linked to the new Order
        db_items_map = {item.id: item for item in items_in_db}
        order_items_to_create = []
        for item_id, cart_item in order_data.cart.items():
            db_item = db_items_map.get(item_id)
            order_items_to_create.append(
                OrderItem(
                    order_id=new_order.id,
                    menu_item_id=item_id,
                    menu_item_name=db_item.name,
                    quantity=cart_item.quantity,
                    price_per_item=db_item.price # Secure price from DB
                )
            )
        self.db.add_all(order_items_to_create)
        self.db.commit()

        # 5. Prepare data for Midtrans
        transaction_details = {
            'order_id': f"ORDER-{new_order.id}-{datetime.now().timestamp()}",
            'gross_amount': net_amount
        }
        
        customer_details = {
            'first_name': order_data.fullname,
            'phone': order_data.phone,
            'billing_address': {
                'address': order_data.address if order_data.address else "N/A"
            }
        }
        
        # Prepare item_details for Midtrans (optional but good)
        midtrans_items = []
        for item in order_items_to_create:
            midtrans_items.append({
                "id": item.menu_item_id,
                "price": item.price_per_item,
                "quantity": item.quantity,
                "name": item.menu_item_name
            })
        
        if discount_amount > 0:
            midtrans_items.append({
                "id": "DISCOUNT",
                "price": -discount_amount,
                "quantity": 1,
                "name": f"Promo {order_data.promo_code}"
            })

        # 6. Create Midtrans Snap Transaction
        try:
            parameter = {
                'transaction_details': transaction_details,
                'customer_details': customer_details,
                'item_details': midtrans_items
            }
            transaction = snap.create_transaction(parameter)
            
            # 7. Save Midtrans order ID to our DB
            new_order.midtrans_order_id = transaction_details['order_id']
            self.db.commit()
            
            return OrderResponse(token=transaction['token'], order_id=new_order.id)
            
        except Exception as e:
            self.db.rollback() # Rollback order creation if Midtrans fails
            raise HTTPException(status_code=500, detail=f"Midtrans API Error: {str(e)}")


# --- API Endpoints (Routes) ---

@app.get("/", response_class=HTMLResponse)
def read_root():
    with open("index.html") as f:
        return HTMLResponse(content=f.read(), status_code=200)

@app.get("/menu-items-html", response_class=HTMLResponse)
def get_menu_items_html(
    db: Session = Depends(get_db),
    search: Optional[str] = Query(None),
    category: Optional[str] = Query(None)
):
    """
    This endpoint is called by HTMX to get the menu items.
    It now supports search and category filtering.
    """
    query = db.query(MenuItem)
    
    if search:
        # Use ilike for case-insensitive search
        query = query.filter(MenuItem.name.ilike(f"%{search}%"))
        
    if category:
        query = query.filter(MenuItem.category == category)
        
    menu_items = query.order_by(MenuItem.name).all()
    
    if not menu_items:
        return '<div class="col-span-full text-center text-gray-500 py-10">No menu items match your search.</div>'

    html_content = ""
    for item in menu_items:
        # **PERBAIKAN UX ADA DI SINI**
        html_content += f"""
        <div class="bg-white rounded-xl shadow-lg overflow-hidden flex flex-col transition-all duration-300 hover:shadow-xl">
            <img src="{item.image_url}" alt="{item.name}" class="h-48 w-full object-cover">
            <div class="p-5 flex flex-col flex-grow">
                <span class="text-sm font-semibold text-indigo-600 bg-indigo-100 px-2 py-0.5 rounded-full self-start">{item.category}</span>
                <h3 class="text-xl font-bold text-gray-900 mt-3">{item.name}</h3>
                <p class="text-lg font-semibold text-gray-700 mt-1 mb-4">Rp {item.price:,}</p>
                
                <div class="mt-auto">
            
                    <template x-if="!cart['{item.id}']">
                        <button 
                            type="button"
                            @click="addToCart('{item.id}', '{item.name}', {item.price})"
                            class="w-full bg-indigo-600 text-white px-4 py-2 rounded-lg font-semibold shadow hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-opacity-75 transition duration-200">
                            Add to Cart <i class="fa-solid fa-cart-plus ml-2"></i>
                        </button>
                    </template>

                    <template x-if="cart['{item.id}']">
                        <div class="flex items-center justify-between space-x-2">
                            <button 
                                type="button" 
                                @click="removeFromCart('{item.id}')" 
                                class="bg-gray-200 text-gray-700 w-10 h-10 rounded-lg flex items-center justify-center hover:bg-gray-300 transition-colors duration-150">
                                <i class="fa-solid fa-minus text-sm"></i>
                            </button>
                            
                            <span 
                                class="text-lg font-bold text-gray-900" 
                                x-text="cart['{item.id}'].quantity">
                            </span>
                            
                            <button 
                                type="button" 
                                @click="addToCart('{item.id}', '{item.name}', {item.price})" 
                                class="bg-indigo-600 text-white w-10 h-10 rounded-lg flex items-center justify-center hover:bg-indigo-700 transition-colors duration-150">
                                <i class="fa-solid fa-plus text-sm"></i>
                            </button>
                        </div>
                    </template>
                </div>

            </div>
        </div>
        """
    
    return html_content


@app.post("/apply-promo", response_model=PromoResponse)
def apply_promo_code(request: PromoRequest, db: Session = Depends(get_db)):
    """
    Validates a promo code against the cart.
    """
    service = TransactionService(db)
    try:
        response = service.validate_promo_code(request.promo_code, request.cart)
        return response
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/create-order", response_model=OrderResponse)
def create_order(request: OrderRequest, db: Session = Depends(get_db)):
    """
    Creates a final order in the database and gets a Midtrans payment token.
    """
    service = TransactionService(db)
    try:
        response = service.create_order_and_transaction(request)
        return response
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- Webhook Endpoint (For production) ---
@app.post("/midtrans-webhook")
async def midtrans_webhook(request: Request, db: Session = Depends(get_db)):
    """
    Handles payment notifications from Midtrans.
    This is crucial for updating order status in production.
    """
    try:
        body = await request.json()
        order_id_full = body.get('order_id')
        transaction_status = body.get('transaction_status')
        fraud_status = body.get('fraud_status')

        # TODO: Add signature key verification for security
        # api_key = settings.MIDTRANS_SECRET_KEY
        # ... verification logic ...
        
        print(f"Webhook received for Order ID: {order_id_full}, Status: {transaction_status}")

        if not order_id_full:
            raise HTTPException(status_code=400, detail="No order_id in webhook")

        # Find the order in our DB
        # We stored the full Midtrans order ID, e.g., "ORDER-1-1678886400.0"
        order = db.query(Order).filter(Order.midtrans_order_id == order_id_full).first()

        if not order:
            print(f"Webhook Error: Order not found for Midtrans ID {order_id_full}")
            # Return 200 so Midtrans stops sending, but log it
            return {"status": "ok", "message": "Order not found but acknowledged"}

        # Update order status based on Midtrans notification
        new_status = order.status
        if transaction_status == 'capture':
            if fraud_status == 'accept':
                new_status = 'paid'
        elif transaction_status == 'settlement':
            new_status = 'paid'
        elif transaction_status in ['cancel', 'deny', 'expire']:
            new_status = 'failed'
        
        if new_status != order.status:
            order.status = new_status
            db.commit()
            print(f"Updated Order {order.id} status to {new_status}")
        
        return {"status": "ok"}
        
    except Exception as e:
        print(f"Error processing webhook: {e}")
        raise HTTPException(status_code=500, detail="Webhook processing error")

# --- To run this app (from terminal): ---
# uvicorn main:app --host 0.0.0.0 --port {settings.PORT} --reload

