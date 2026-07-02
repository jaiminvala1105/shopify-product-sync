"""
Database Models Module.

Defines the SQLAlchemy ORM models representing the Shopify data schema:
- Product: Stores core product metadata.
- Variant: Stores purchasing options, pricing, and inventory details for each product.
- Image: Stores product image assets and URLs.

Relationships are established using foreign keys and cascades to maintain integrity.
"""

from sqlalchemy import Column, String, Integer, Numeric, DateTime, ForeignKey, BigInteger
from sqlalchemy.orm import relationship
from app.database import Base

class Product(Base):
    """
    Represents a Shopify Product.
    
    Why it exists: Stores the core entity information such as product title,
    vendor type, handle (URL-friendly string), and Shopify timestamps.
    """
    __tablename__ = "products"

    # We use Shopify's ID as the primary key since it is a globally unique BigInt
    id = Column(BigInteger, primary_key=True, autoincrement=False)
    title = Column(String, nullable=False)
    vendor = Column(String, nullable=True)
    product_type = Column(String, nullable=True)
    handle = Column(String, nullable=True)
    created_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, nullable=True)

    # Relationships:
    # A product has a 1-to-many relationship with variants and images.
    # 'cascade="all, delete-orphan"' ensures that when a product is deleted,
    # its associated variants and images are also deleted from the database.
    variants = relationship("Variant", back_populates="product", cascade="all, delete-orphan")
    images = relationship("Image", back_populates="product", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Product(id={self.id}, title='{self.title}')>"


class Variant(Base):
    """
    Represents a Shopify Product Variant.
    
    Why it exists: A product may have multiple variations (e.g. Size, Color).
    Each variant contains unique pricing, SKU, and inventory details.
    
    Why the relationship is needed: Every variant belongs to a single parent Product.
    The foreign key (product_id) links the variant back to its parent.
    """
    __tablename__ = "variants"

    # Shopify's unique variant ID as primary key
    id = Column(BigInteger, primary_key=True, autoincrement=False)
    
    # Foreign key referencing parent product
    product_id = Column(BigInteger, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    
    title = Column(String, nullable=False)
    price = Column(Numeric(10, 2), nullable=True)  # Up to 99,999,999.99
    sku = Column(String, nullable=True)
    inventory_quantity = Column(Integer, nullable=True)
    barcode = Column(String, nullable=True)
    created_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, nullable=True)

    # Back-reference relationship to parent Product
    product = relationship("Product", back_populates="variants")

    def __repr__(self):
        return f"<Variant(id={self.id}, title='{self.title}', sku='{self.sku}')>"


class Image(Base):
    """
    Represents a Shopify Product Image.
    
    Why it exists: Stores URL links to product images so they can be synchronized.
    
    Why the relationship is needed: Each image belongs to a specific product.
    The foreign key (product_id) maintains this association.
    """
    __tablename__ = "images"

    # Shopify's unique image ID as primary key
    id = Column(BigInteger, primary_key=True, autoincrement=False)
    
    # Foreign key referencing parent product
    product_id = Column(BigInteger, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    
    src = Column(String, nullable=False)  # Image URL source
    alt = Column(String, nullable=True)
    position = Column(Integer, nullable=True)
    created_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, nullable=True)

    # Back-reference relationship to parent Product
    product = relationship("Product", back_populates="images")

    def __repr__(self):
        return f"<Image(id={self.id}, src='{self.src}')>"
