from flask_caching import Cache

# Single shared cache instance, same pattern as database.py's `db` —
# defined here so any route file can import it without circular
# imports, then wired to the actual Flask app via cache.init_app(app)
# in app.py.
cache = Cache()