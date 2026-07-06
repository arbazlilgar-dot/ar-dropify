# AR Dropify - E-Commerce Platform

AR Dropify is a full-featured Django-based E-commerce platform built for modern online retail. It provides a robust backend, intuitive dashboard, and secure transaction handling.

## Features
- **User Authentication:** Secure login, registration, and OTP-based password recovery.
- **Product Management:** Complete CRUD operations for products, categories, and brands.
- **Shopping Cart & Wishlist:** Session-based cart and persistent user wishlist.
- **Checkout System:** Integrated with Razorpay for secure payments.
- **Order Management:** Real-time order tracking, email notifications, and invoice generation.
- **Admin Dashboard:** Comprehensive dashboard for managing orders, products, and users.
- **Coupon System:** Support for flat and percentage-based discounts.

## Project Structure
```
AR_Dropify/
├── ardropify_core/       # Main project settings and configurations
├── app_accounts/         # Authentication, User Profiles, Auth Views, Products
├── app_cart/             # Cart logic, Checkout, Wishlist functionality
├── app_dashboard/        # Admin and User Dashboards
├── media/                # User-uploaded media (ignored in git)
├── static/               # Static assets (CSS, JS, Images)
└── templates/            # HTML Templates
```

## Screenshots
> *(Placeholders for project screenshots)*
- **Home Page**: `![Home](screenshots/home.png)`
- **Dashboard**: `![Dashboard](screenshots/dashboard.png)`

## Installation Guide

1. **Clone the repository:**
   ```bash
   git clone https://github.com/your-username/ar-dropify.git
   cd ar-dropify
   ```

2. **Create a virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Environment Configuration:**
   - Copy `.env.example` to `.env`
   - Fill in your `SECRET_KEY`, `EMAIL_HOST_PASSWORD`, and `RAZORPAY_KEYS` in the `.env` file.

5. **Run Migrations:**
   ```bash
   python manage.py migrate
   ```

6. **Create a Superuser:**
   ```bash
   python manage.py createsuperuser
   ```

7. **Run the Development Server:**
   ```bash
   python manage.py runserver
   ```

## Known Limitations
- The current database is SQLite. For production deployments, it is strongly recommended to migrate to PostgreSQL or MySQL.
- Email delivery relies on SMTP configuration which may be rate-limited by providers like Gmail.

## Future Roadmap
- Add multi-language support (i18n).
- Integrate advanced analytics and reporting in the dashboard.
- Migrate to PostgreSQL for scalable production use.
- Add social login (Google/Facebook).

## License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
