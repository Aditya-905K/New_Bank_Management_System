import psycopg2

def connect_to_db() :
    try :
        connection = psycopg2.connect(
            host = "localhost",
            port = "5432",
            database = "BankData",
            user = "postgres",
            password = "aditya12345"
        )

        print("Connected to postgers database")
        return connection
    
    except Exception as err :
        print(f"Error occured as {err}")
        return None

if __name__ == "__main__" :
     conn = connect_to_db()
     if conn :
         conn.close()
         print("Connection Closed. ")