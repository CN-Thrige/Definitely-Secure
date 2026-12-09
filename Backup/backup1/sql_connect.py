import micropg_lite
import network
import time

ssid = 'ITEK 2nd'
password = '2nd_Semester_E26'

"""from

https://pypi.org/project/micropg-lite/
 """

wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(ssid, password)
ip_adresse = '10.10.131.202'

while not wlan.isconnected():
    print("Wi-Fi status:", wlan.status())
    time.sleep(1)

print("Wi-Fi connected")


def local_admin_conn():
    return micropg_lite.connect(
            host = ip_adresse,
            database = 'postgres',
            user = 'postgres',
            password = '1', #should probaly be encrypted...
            port = 5432
            )


def cloud_admin_conn():
    return micropg_lite.connect(
        host= ip_adresse, #change to ip-adresse (raspberry pi)
        database='postgres',
        user='postgres',
        password='1',
        port=5432
        )

def local_conn(): #accesing the local sql-server / get connection to the server
    return micropg_lite.connect(
        host = ip_adresse,
        database = 'localDatabase',
        user = 'postgres',
        password = '1', #should probaly be encrypted...
        port = 5432
        )

def cloud_conn(): #accesing the local sql-server / get connection to the server
    return micropg_lite.connect(
        host = ip_adresse, #change to ip-adresse (raspberry pi)
        database = 'imageCloudDatabase',
        user = 'postgres',
        password = '1', #change to the one on the raspberry pi
        port = 5432
        )


