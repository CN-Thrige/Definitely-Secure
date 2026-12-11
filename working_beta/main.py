import time
from sql_connect import local_conn
from finger_print_reader import FingerPrintReader
from display import Display
from rotary_encoder import RotaryEncoder
from admin import Admin
from accounts import Accounts
from server import CloudWebManager, LocalWebManager
from debug import debug


def does_admin_exist():
    conn = local_conn()
    curr = conn.cursor()
    try:
        curr.execute("SELECT fingerprint_id FROM administrator_fingerprint WHERE admin_slot = 1")
        return len(curr.fetchall()) > 0
    finally:
        curr.close()
        conn.close()


def scroll(display, encoder, local, cloud):
    websites = local.get_websites()
    index = 0

    while websites:
        index = encoder.read_rotation(len(websites) - 1)
        website_id, _ = websites[index]
        image_data = cloud.get_website_image(website_id)
        display.show_image(image_data)

        if encoder.read_button():
            return local.get_credentials(website_id)

    return None


def login(display, admin):
    display.show_text(["Place finger", "on the sensor"])
    return admin.login()


def main():
    debug()
    print("Initializing hardware...")

    display = Display()
    encoder = RotaryEncoder()
    fingerprint = FingerPrintReader()      # pins are set inside the class

    connected = fingerprint.is_connected()
    print("Sensor connected:", connected)
    if not connected:
        print("Running UART diagnostic check...")
        print("raw reply:", fingerprint.raw_probe())
        print("working baud rate:", fingerprint.find_baud())

    admin = Admin(reader=fingerprint)
    accounts = Accounts(admin)
    cloud = CloudWebManager()
    local = LocalWebManager(cloud, admin)

    menu_items = [
        "Create administrator account",
        "Add websites or app accounts",
        "Access websites or app accounts",
        "Delete websites or app account",
        "Exit",
    ]

    index = 0
    last_index = -1
    scroll_offset = 0

    while True:
        index = encoder.read_rotation(len(menu_items) - 1)

        if index != last_index:
            if index >= scroll_offset + 3:
                scroll_offset = index - 2
            elif index < scroll_offset:
                scroll_offset = index

            visible_items = menu_items[scroll_offset:scroll_offset + 3]
            display.show_menu(visible_items, index - scroll_offset)
            last_index = index

        time.sleep_ms(20)

        if encoder.read_button():
            print("CLICK WORKS")
            choice = menu_items[index]

            if choice == "Create administrator account":
                display.show_text([
                    "Administrator",
                    "Signup started",
                ])
                admin.signup()

            elif choice == "Add websites or app accounts" and login(display, admin):
                accounts.create_account()

            elif choice == "Access websites or app accounts" and login(display, admin):
                credentials = scroll(display, encoder, local, cloud)
                if not credentials:
                    lines = ["No credentials"]
                else:
                    lines = [str(item) for item in credentials] if isinstance(credentials, (list, tuple)) else [str(credentials)]
                display.show_text(lines, 0)

            elif choice == "Delete websites or app account" and login(display, admin):
                accounts.delete_account()

            elif choice == "Exit":
                break


if __name__ == "__main__":
    main()