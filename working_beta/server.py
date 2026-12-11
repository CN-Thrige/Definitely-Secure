from sql_connect import local_conn, cloud_conn
from encryption_key import MASTER_KEY
from admin import Admin

import ujson
import os

#variables
server_admin = Admin()


class CloudWebManager:
    def __init__(self):
        pass

    def fetch_websites(self):
        conn = local_conn()
        curr = conn.cursor()
        
        curr.execute("SELECT website_id, website_app FROM website")
        rows = curr.fetchall()
        curr.close()
        conn.close()
        return rows

    def upload_website_image(self, website_id, image_path):
        conn = cloud_conn()
        curr = conn.cursor()
        curr.execute("SELECT 1 FROM website_images WHERE website_id = %s", (website_id,))

        rows = curr.fetchall()
        if rows:
            curr.close()
            conn.close()
            return
        else: 
            with open(image_path, "rb") as image_file:  #rb = read binary
                image_data = image_file.read()
                curr.execute("INSERT INTO website_images (website_id, image_data) VALUES (%s, %s)", (website_id, image_data))
        
        conn.commit()
        curr.close()
        conn.close()
    
    def get_website_image(self, website_id):
        conn = cloud_conn()
        curr = conn.cursor()

        curr.execute("""
            SELECT image_data
            FROM website_images
            WHERE website_id = %s
        """, (website_id,))

        rows = curr.fetchall()
        curr.close()
        conn.close()
        return rows[0][0] if rows else None

    def upload_all_website_images(self, folder="website_images"):
        websites = self.fetch_websites()

        for filename in os.listdir(folder):
            if filename.endswith(".jpg"):
                stem = filename[:-4]
                for website_id, website_name in websites:
                    if website_name == stem: #stem matches the file with website_name
                        self.upload_website_image(website_id, folder + "/" + filename)

class LocalWebManager:
    def __init__(self, cloud_manager, server_admin):
        self.cloud_manager = cloud_manager
        self.server_admin = server_admin

    def get_websites(self):
        conn = local_conn()
        curr = conn.cursor()
        curr.execute("SELECT website_id, website_app FROM website")
        
        rows = curr.fetchall()
        curr.close()
        conn.close()
        return rows

    def get_credentials(self, website_id):
        conn = local_conn()
        curr = conn.cursor()
        
        curr.execute("""
        SELECT username,
        pgp_sym_decrypt(password, pgp_sym_decrypt(encrypted_key, %s::text))FROM users WHERE website_id = %s
        """, (MASTER_KEY, website_id))

        rows = curr.fetchall()
        curr.close()

        conn.close()
        return rows