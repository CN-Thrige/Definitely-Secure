from sql_connect import local_conn, cloud_conn
from finger_print_reader import FingerPrintReader
from display import Display
from rotary_encoder import RotaryEncoder
from admin import Admin
from accounts import Accounts
from server import CloudWebManager, LocalWebManager

#imported modules / variables
display = Display()
encoder = RotaryEncoder(1,2,3) #missing gpio pins, add them 09/12
fingerprint = FingerPrintReader()
admin = Admin()
accounts = Accounts(admin)
cloud = CloudWebManager()

local = LocalWebManager(cloud, admin)
#websites = local.get_websites()


#main
def main(): 
    
    if not does_admin_exist():
        display.show_text(["No admin found", "Create admin first"], 0)
        admin.signup()
    
    else:
        display.show_text(["Welcome", "Press to enter"], 0)
        clicked = encoder.read_button()            
        if clicked:
            index = 0 #0 = True

    #menu list
    menu_items = [
        "Create administrator account",
        "Add websites or app accounts",
        "Access websites or app accounts",
        "Delete websites or app account",
        "Exit",]

    index = 0
    while True:
        index = encoder.read_rotation(index, len(menu_items)- 1)
        display.show_text(menu_items, index)
        
        if encoder.read_button(): #read_button is from rotary_encoder
            choice = menu_items[index]
            
            if choice == "Create administrator account":
                admin.signup()

            elif choice == "Add websites or app accounts" and admin.login():
                accounts.create_account()

            elif choice == "Access websites or app accounts" and admin.login():
                credidentials = scroll()
                if not credidentials:
                    lines = ["No credentials"]
                else:
                    try:
                        lines = [str(item) for item in credidentials]
                    except TypeError:
                        lines = [str(credidentials)]
                display.show_text(lines,0)

            elif choice == "Delete websites or app account" and admin.login():
                accounts.delete_account()

            elif choice == "Exit" and admin.login():
                break

def does_admin_exist():
    conn = local_conn()
    curr = conn.cursor()
    curr.execute("SELECT fingerprint_id FROM administrator_fingerprint WHERE admin_slot = 1")

    
    found = len(curr.fetchall()) > 0
    curr.close()
    conn.close()
    return found 



def scroll():
    websites = local.get_websites()
    index = 0

    while websites:
        index = encoder.read_rotation(index, len(websites) -1)
        website_id, _ = websites[index]
        image_data = cloud.get_website_image(website_id)
        display.show_image(image_data)

        if encoder.read_button():
            return local.get_credentials(website_id)


if __name__ == "__main__":
    main()