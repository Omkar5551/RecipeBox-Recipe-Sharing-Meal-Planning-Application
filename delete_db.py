import os

# Delete the database file
if os.path.exists('recipebox.db'):
    os.remove('recipebox.db')
    print("✅ recipebox.db deleted successfully!")
else:
    print("❌ recipebox.db not found!")