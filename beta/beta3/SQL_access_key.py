from psycopg2 import * #wildcard = import everything 



def local_conn(): #accesing the local sql-server / get connection to the server
    return connect(
        host = '127.0.0.1',
        dbname = 'localDatabase',
        user = 'postgres',
        password = '1', #should probaly be encrypted...
        port = 5432
        )

def cloud_conn(): #accesing the local sql-server / get connection to the server
    return connect(
        host = 'localhost', #change to ip-adresse (raspberry pi)
        dbname = 'imageCloudDatabase',
        user = 'postgres',
        password = '1', #change to the one on the raspberry pi
        port = 5432
        )


