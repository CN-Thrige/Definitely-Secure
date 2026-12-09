from finger_print_reader import FingerPrintReader
from sql_connect import local_conn

class Admin:

    def __init__(self):
        self.authenticated = False 
        """self.authenticated is super important, as it automates the log in process.
        it makes the user experiance waaaaaaaaaaay better"""

        self.reader =FingerPrintReader()

    def signup(self):
        conn = local_conn()
        curr = conn.cursor()

        curr.execute("""
        SELECT fingerprint_id
        FROM administrator_fingerprint
        WHERE admin_slot = 1
        """)

        result = curr.fetchall()

        if len(result) > 0:
            print("An administrator is already registered.")
            curr.close()
            conn.close()
            return False
        
        fingerprint_id = 1

        success = self.reader.enroll_fingerprint(fingerprint_id)

        if success:
            curr.execute("""
            INSERT INTO administrator_fingerprint (admin_slot, fingerprint_id)
            VALUES (%s, %s)
            """, [1, fingerprint_id])

            print("Administrator fingerprint registered")
            conn.commit()

        else:
            print("Fingerprint registration failed")

        curr.close()
        conn.close()
        return success

    
    def login(self): #have both options in case finger print can't be used
        self.authenticated = False

        if not self.reader.is_connected():
            print("Fingerprint reader not connected")
            return False

        fingerprint_id = self.reader.search_fingerprint()
        conn = local_conn()
        curr = conn.cursor()

        curr.execute("""
        SELECT fingerprint_id
        FROM administrator_fingerprint
        WHERE admin_slot = 1
        """)

        result = curr.fetchall()

        if len(result) == 0:
            print("No administrator registered.")
            curr.close()
            conn.close()
            return False

        if fingerprint_id == result[0][0]:
            print("Administrator login successful")
            self.authenticated = True
        
        else:
            print("Fingerprint not recognised")
        
        curr.close()
        conn.close()
        return self.authenticated