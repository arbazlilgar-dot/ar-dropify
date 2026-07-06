import os
import django
from django.core.files.base import ContentFile
from decimal import Decimal
import urllib.request

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ardropify_core.settings')
django.setup()

from app_accounts.models import Category, Brand, Product

def run_seed():
    print("Clearing old data...")
    Product.objects.all().delete()
    Brand.objects.all().delete()
    Category.objects.all().delete()

    print("Creating Categories...")
    electronics, _ = Category.objects.get_or_create(name="Electronics & Gadgets")
    fashion, _ = Category.objects.get_or_create(name="Fashion & Clothing")
    home, _ = Category.objects.get_or_create(name="Home & Furniture")
    beauty, _ = Category.objects.get_or_create(name="Beauty & Personal Care")

    print("Creating Brands...")
    boat, _ = Brand.objects.get_or_create(name="boAt")
    samsung, _ = Brand.objects.get_or_create(name="Samsung")
    nike, _ = Brand.objects.get_or_create(name="Nike")
    fireboltt, _ = Brand.objects.get_or_create(name="Fire-Boltt")
    maybelline, _ = Brand.objects.get_or_create(name="Maybelline")
    urbanladder, _ = Brand.objects.get_or_create(name="UrbanLadder")

    products_data = [
        {
            "name": "boAt Rockerz 450 Bluetooth Wireless Headphone",
            "description": "Up to 15 hours playback. 40mm drivers.",
            "short_description": "Wireless Bluetooth headphones with deep bass.",
            "category": electronics,
            "brand": boat,
            "stock": 150,
            "sku": "BT-RCKZ-450",
            "selling_price": "899.00",
            "original_price": "3190.00",
            "rating": "4.3",
            "review_count": 12847,
            "image_url": "https://images.unsplash.com/photo-1618366712010-f4ae9c647dcb?w=500&q=80"
        },
        {
            "name": "Samsung Galaxy M14 5G (6GB RAM, 128GB)",
            "description": "50MP Triple Cam, 6000mAh Battery.",
            "short_description": "Latest 5G smartphone from Samsung.",
            "category": electronics,
            "brand": samsung,
            "stock": 50,
            "sku": "SAM-M14-5G",
            "selling_price": "10999.00",
            "original_price": "19999.00",
            "rating": "4.1",
            "review_count": 23456,
            "image_url": "https://images.unsplash.com/photo-1598327105666-5b89351cb315?w=500&q=80"
        },
        {
            "name": "Nike Air Max 270 Running Shoes - Red",
            "description": "Comfortable, breathable running shoes.",
            "short_description": "Premium athletic footwear.",
            "category": fashion,
            "brand": nike,
            "stock": 200,
            "sku": "NK-AM270-RD",
            "selling_price": "3499.00",
            "original_price": "7799.00",
            "rating": "4.5",
            "review_count": 5321,
            "image_url": "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=500&q=80"
        },
        {
            "name": "Fire-Boltt Ninja Fit Pro Smartwatch SpO2",
            "description": "1.69 display, multiple sports modes, SpO2.",
            "short_description": "Fitness tracking smartwatch.",
            "category": electronics,
            "brand": fireboltt,
            "stock": 80,
            "sku": "FB-NJFIT-PRO",
            "selling_price": "1499.00",
            "original_price": "4699.00",
            "rating": "4.0",
            "review_count": 9102,
            "image_url": "https://images.unsplash.com/photo-1579586337278-3befd40fd17a?w=500&q=80"
        },
        {
            "name": "Maybelline Fit Me Foundation + Concealer Combo",
            "description": "Matte finish foundation with matching concealer.",
            "short_description": "Perfect makeup base combo.",
            "category": beauty,
            "brand": maybelline,
            "stock": 300,
            "sku": "MB-FITME-CMB",
            "selling_price": "399.00",
            "original_price": "799.00",
            "rating": "4.6",
            "review_count": 18290,
            "image_url": "https://images.unsplash.com/photo-1596462502278-27bf85033e5a?w=500&q=80"
        },
        {
            "name": "Premium 3-Seater Velvet Sofa - Emerald Green",
            "description": "Luxury living room sofa. High density foam.",
            "short_description": "Comfortable 3-seater living room sofa.",
            "category": home,
            "brand": urbanladder,
            "stock": 10,
            "sku": "UL-SOFA-3S-EG",
            "selling_price": "14999.00",
            "original_price": "24999.00",
            "rating": "4.4",
            "review_count": 3214,
            "image_url": "https://images.unsplash.com/photo-1555041469-a586c61ea9bc?w=500&q=80"
        }
    ]

    print("Creating Products...")
    for data in products_data:
        image_url = data.pop('image_url')
        product = Product(**data)
        
        # Download and save the image
        try:
            req = urllib.request.Request(image_url, headers={'User-Agent': 'Mozilla/5.0'})
            response = urllib.request.urlopen(req)
            filename = product.sku + ".jpg"
            product.image.save(filename, ContentFile(response.read()), save=False)
        except Exception as e:
            print(f"Failed to download image for {product.name}: {e}")
            
        product.save()
        print(f"Created: {product.name}")

    print("Seed data successfully created!")

if __name__ == '__main__':
    run_seed()
