
from pathlib import Path

import environ
import logging

BASE_DIR = Path(__file__).resolve().parent.parent
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "errfile": {
            "level": "ERROR",
            "class": "logging.FileHandler",
            "filename": BASE_DIR / "django_errors.log",
        },
    },
    "loggers": {
        "django.request": {
            "handlers": ["errfile"],
            "level": "ERROR",
            "propagate": True,
        },
    },
}

env = environ.Env()

environ.Env.read_env()

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/5.0/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = 'django-insecure-$r0htoqbh*rx0b-(@x%@$ec8i%76i*m274$t#hb0f@sggzynm('

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True
from pathlib import Path

import environ


env = environ.Env()

environ.Env.read_env()

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/5.0/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = 'django-insecure-$r0htoqbh*rx0b-(@x%@$ec8i%76i*m274$t#hb0f@sggzynm('

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True
if DEBUG:
    ALLOWED_HOSTS = ['127.0.0.1', 'localhost']
else:
    ALLOWED_HOSTS = [
        '127.0.0.1',
        'localhost',
        '16.171.91.15',  # <-- Ваш публичный IP
    ]


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'corsheaders',
    'api',
    'rest_framework.authtoken',
    'telegram_bot',

]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

BOT_INSTALLED_APPS = [
    'bot_apps.start_page',
    'bot_apps.user_dashboard',
    'bot_apps.appointment',
    'bot_apps.another',
    'bot_apps.call_an_ambulance',
    'bot_apps.contacts',
    'bot_apps.operators',
    'bot_apps.intervention',



]

ROOT_URLCONF = 'Medikom.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates']
        ,
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'Medikom.wsgi.application'


if DEBUG:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
else:
    DATABASES = {
        'default': env.db(),
    }


# Password validation
# https://docs.djangoproject.com/en/5.0/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.0/topics/i18n/

USE_L10N = True
LANGUAGE_CODE = 'uk'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.0/howto/static-files/

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'  # Измените путь, если нужно

# Добавьте это, если у вас есть дополнительные директории со статическими файлами
STATICFILES_DIRS = [
    BASE_DIR / "static",
]

# Используйте WhiteNoise для хранения статических файлов
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'


# Default primary key field type
# https://docs.djangoproject.com/en/5.0/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Site URL configuration
# This setting is used to dynamically determine the base URL of the site based on the environment.
# It's used in various parts of the application to build URLs, such as in the EasyPay integration.
# In debug mode, we use localhost, and in production, we use the Heroku app URL.
if DEBUG:
    SITE_URL = 'http://localhost:8000'
else:
    SITE_URL = env('SITE_URL', )


#TelegramBot

GROUP_AID_CALL: int = env('GROUP_LOG', ) if DEBUG else env('GROUP_AID_CALL', )
GROUP_APPOINTMENTS = env('GROUP_LOG', ) if DEBUG else env('GROUP_APPOINTMENTS', )
GROUP_INTERVENTION = env('GROUP_LOG', ) if DEBUG else env('GROUP_INTERVENTION', )
GROUP_HOSPITALIZATION = env('GROUP_LOG', ) if DEBUG else env('GROUP_HOSPITALIZATION', )
GROUP_LOG = env('GROUP_LOG', )
TG_BOT_API_TOKEN: str = env('DEBUG_TG_BOT_API_TOKEN', ) if DEBUG else env('TG_BOT_API_TOKEN', )


admins_str = env('ADMINS', )
admins_list_str = admins_str.split(',')
admins = [int(admin_id) for admin_id in admins_list_str if admin_id]

# Django REST

REST_FRAMEWORK = {
    # 'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.LimitOffsetPagination',
    # 'PAGE_SIZE': 100,
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
    ]
}

if DEBUG:
    CORS_ALLOW_ALL_ORIGINS = True
else:
    CORS_ALLOWED_ORIGINS = [
        "http://16.171.91.15",
        # можно добавить и другие источники,
        # например, http://localhost:3000, если нужно.
    ]

# ELEKS credentials fo connection
DOCTOR_ELEKS = {
    'INSTALLATION_GUID' : env('INSTALLATION_GUID', ),
    'LOGIN': env('LOGIN', ),
    'PASSWORD': env('PASSWORD', ),

}
#Easypay CREDENTIALS
EASYPAY_CREDENTIALS = {
    'PARTNER_KEY': env('PARTNER_KEY', ),
    'LOCALE': "ua",
    'CREATE_APP_URL':  "https://api.easypay.ua/api/system/createApp",
    'CREATE_PAGE_URL':  'https://api.easypay.ua/api/system/createPage',
    'CREATE_ORDER_URL': 'https://api.easypay.ua/api/merchant/createOrder',
    'SERVICE_KEY': env('SERVICE_KEY', ),
    'SECRET_KEY': env('SECRET_KEY', )

}

if DEBUG:
    ALLOWED_HOSTS = ['127.0.0.1', 'localhost']
else:
    ALLOWED_HOSTS = [
        '127.0.0.1',
        'localhost',
        '16.171.91.15',  # <-- Ваш публичный IP
    ]


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'corsheaders',
    'api',
    'rest_framework.authtoken',
    'telegram_bot',

]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

BOT_INSTALLED_APPS = [
    'bot_apps.start_page',
    'bot_apps.user_dashboard',
    'bot_apps.appointment',
    'bot_apps.another',
    'bot_apps.call_an_ambulance',
    'bot_apps.contacts',
    'bot_apps.operators',
    'bot_apps.intervention',



]

ROOT_URLCONF = 'Medikom.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates']
        ,
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'Medikom.wsgi.application'


if DEBUG:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
else:
    DATABASES = {
        'default': env.db(),
    }


# Password validation
# https://docs.djangoproject.com/en/5.0/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.0/topics/i18n/

USE_L10N = True
LANGUAGE_CODE = 'uk'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.0/howto/static-files/

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'  # Измените путь, если нужно

# Добавьте это, если у вас есть дополнительные директории со статическими файлами
STATICFILES_DIRS = [
    BASE_DIR / "static",
]

# Используйте WhiteNoise для хранения статических файлов
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'


# Default primary key field type
# https://docs.djangoproject.com/en/5.0/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Site URL configuration
# This setting is used to dynamically determine the base URL of the site based on the environment.
# It's used in various parts of the application to build URLs, such as in the EasyPay integration.
# In debug mode, we use localhost, and in production, we use the Heroku app URL.
if DEBUG:
    SITE_URL = 'http://localhost:8000'
else:
    SITE_URL = env('SITE_URL', )


#TelegramBot

GROUP_AID_CALL: int = env('GROUP_LOG', ) if DEBUG else env('GROUP_AID_CALL', )
GROUP_APPOINTMENTS = env('GROUP_LOG', ) if DEBUG else env('GROUP_APPOINTMENTS', )
GROUP_INTERVENTION = env('GROUP_LOG', ) if DEBUG else env('GROUP_INTERVENTION', )
GROUP_HOSPITALIZATION = env('GROUP_LOG', ) if DEBUG else env('GROUP_HOSPITALIZATION', )
GROUP_LOG = env('GROUP_LOG', )
TG_BOT_API_TOKEN: str = env('DEBUG_TG_BOT_API_TOKEN', ) if DEBUG else env('TG_BOT_API_TOKEN', )


admins_str = env('ADMINS', )
admins_list_str = admins_str.split(',')
admins = [int(admin_id) for admin_id in admins_list_str if admin_id]

# Django REST

REST_FRAMEWORK = {
    # 'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.LimitOffsetPagination',
    # 'PAGE_SIZE': 100,
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
    ]
}

if DEBUG:
    CORS_ALLOW_ALL_ORIGINS = True
else:
    CORS_ALLOWED_ORIGINS = [
        "http://16.171.91.15",
        # можно добавить и другие источники,
        # например, http://localhost:3000, если нужно.
    ]

# ELEKS credentials fo connection
DOCTOR_ELEKS = {
    'INSTALLATION_GUID' : env('INSTALLATION_GUID', ),
    'LOGIN': env('LOGIN', ),
    'PASSWORD': env('PASSWORD', ),

}
#Easypay CREDENTIALS
EASYPAY_CREDENTIALS = {
    'PARTNER_KEY': env('PARTNER_KEY', ),
    'LOCALE': "ua",
    'CREATE_APP_URL':  "https://api.easypay.ua/api/system/createApp",
    'CREATE_PAGE_URL':  'https://api.easypay.ua/api/system/createPage',
    'CREATE_ORDER_URL': 'https://api.easypay.ua/api/merchant/createOrder',
    'SERVICE_KEY': env('SERVICE_KEY', ),
    'SECRET_KEY': env('SECRET_KEY', )

}
