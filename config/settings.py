# Database configuration
# MySQL configuration
DATABASE_CONFIG = {
    'host': 'localhost',
    'user': 'root',  # Update with your MySQL username
    'password': 'Ron@ldo7',  # Update with your MySQL password
    'database': 'vehicle_parking_log',  # Database name
    'port': 3306
}

# SQLite configuration (uncomment to use SQLite instead)
# DATABASE_CONFIG = {
#     'ENGINE': 'sqlite',
#     'NAME': 'parking_system.db',
# }

# PostgreSQL configuration (uncomment to use PostgreSQL instead)
# DATABASE_CONFIG = {
#     'ENGINE': 'postgresql',
#     'NAME': 'vehicle_parking_log',
#     'USER': 'your_username',
#     'PASSWORD': 'your_password',
#     'HOST': 'localhost',
#     'PORT': '5432',
# }