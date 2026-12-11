from finger_print_reader import FingerPrintReader, FingerPrintError
from sql_connect import local_conn


class Admin:

    def __init__(self, reader=None):
        self.authenticated = False
        self.reader = reader if reader is not None else FingerPrintReader()

    def signup(self):
        conn = local_conn()
        curr = conn.cursor()
        try:
            curr.execute("""
            SELECT fingerprint_id
            FROM administrator_fingerprint
            WHERE admin_slot = 1
            """)
            result = curr.fetchall()

            if len(result) > 0:
                print("An administrator is already registered.")
                return False

            if not self.reader.is_connected():
                print("Fingerprint reader not connected")
                return False

            fingerprint_id = 1

            # no admin in the database, so any template left in this slot
            # on the sensor is stale (e.g. from testing) - clear it first
            try:
                self.reader.delete(fingerprint_id)
            except FingerPrintError:
                pass                      # slot was already empty

            try:
                print("Place your finger on the sensor...")
                self.reader.enroll(
                    fingerprint_id,
                    on_step=lambda n: print("Sample", n, "of",
                                            self.reader.COLLECT_NUMBER))
            except FingerPrintError as e:
                print("Fingerprint registration failed:", e)
                return False

            curr.execute("""
            INSERT INTO administrator_fingerprint (admin_slot, fingerprint_id)
            VALUES (%s, %s)
            """, [1, fingerprint_id])
            conn.commit()
            print("Administrator fingerprint registered")
            return True
        finally:
            curr.close()
            conn.close()

    def login(self):
        self.authenticated = False

        if not self.reader.is_connected():
            print("Fingerprint reader not connected")
            return False

        try:
            print("Place your finger on the sensor...")
            matched_id = self.reader.search()      # 1..80, or 0 = no match
        except FingerPrintError as e:
            print("Fingerprint reader error:", e)
            return False

        if matched_id == 0:
            print("Fingerprint not recognised")
            return False

        conn = local_conn()
        curr = conn.cursor()
        try:
            curr.execute("""
            SELECT fingerprint_id
            FROM administrator_fingerprint
            WHERE admin_slot = 1
            """)
            result = curr.fetchall()

            if len(result) == 0:
                print("No administrator registered.")
                return False

            if matched_id == result[0][0]:
                print("Administrator login successful")
                self.authenticated = True
            else:
                print("Fingerprint not recognised")

            return self.authenticated
        finally:
            curr.close()
            conn.close()