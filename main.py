from Database import connect_to_db
import hashlib
import string
import random


#Encrypt and verify pin
def hash_pin(pin) :
    return hashlib.sha256(pin.encode()).hexdigest()

def verify_pin(input_pin,stored_hash) :
    return (hash_pin(input_pin) == stored_hash)

#DB and table Initialize
def initialize_tables() :

    connect = connect_to_db()
    if not connect :
        return False

    try : 
        cursor  =  connect.cursor()

        create_accounts_table = """
        CREATE TABLE IF NOT EXISTS accounts (
            account_number VARCHAR(50) PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            pin VARCHAR(64) NOT NULL ,
            balance DECIMAL(50,2) DEFAULT 0.00,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        
        );
        """

        create_audit_table = """
        CREATE TABLE IF NOT EXISTS audit (
            id SERIAL PRIMARY KEY,
            account_number VARCHAR(50),
            holder_name VARCHAR(100),
            action VARCHAR(100) NOT NULL ,
            amount DECIMAL(50,2) DEFAULT 0.00,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (account_number) REFERENCES accounts(account_number)
            ON DELETE CASCADE
        
        );
        """

        cursor.execute(create_accounts_table)
        cursor.execute(create_audit_table)
      

        connect.commit()
        cursor.close()
        return True

    except Exception as error :
        print(f"Error initializing tables occures as {error}")

#Account class

class Account :
    def __init__(self,name = "",pin = "",account_number = ""):
        self.__account_number = (
            account_number if account_number else self.__generate_account_number()
        )
        self.__name = name
        self.__pin = hash_pin(pin)
        self.__balance = 0.0

    @staticmethod
    def __generate_account_number():
        return "".join(random.choices(string.ascii_uppercase + string.digits , k = 10))

    # Getters

    def get_account_number(self):
        return self.__account_number

    def get_name(self):
        return self.__name

    def get_pin_hash(self):
        return self.__pin

    def get_balance(self):
        return self.__balance

    # SETTERS
    
    def set_name(self,name):
        self.__name = name

    def set_pin_hash(self,pin):
        self.__pin = hash_pin(pin)

    def set_balance(self, balance):
        self.__balance = balance


    # Utility

    def deposite(self,amount):
        if amount <= 0:
            return False
        self.__balance += amount
        return True
    
    def withdrawn(self,amount):
            if amount <= 0 or amount > self.__balance :
                return False
            self.__balance -= amount
            return True
        
    # Database CRUD operations
    @classmethod
    def load_from_db(cls,account_number,pin) :

        connection = connect_to_db()
        if not connection :
            return False 
        try : 
            cursor= connection.cursor()
            cursor.execute("SELECT account_number,name,pin,balance FROM accounts WHERE account_number = %s",(account_number,))

            result = cursor.fetchone()
            cursor.close()
            connection.commit()
            if result :
                stored_hash_pin  = result[2]
                if verify_pin(pin,stored_hash_pin) :
                    account = cls(result[1],pin, result[0])
                    account.set_balance(float(result[3]))
                    return account

        except Exception as err:
            print(f"Error loading account , {err}")
            return None


    def save_to_db(self) :
        
        connection = connect_to_db()
        if not connection :
            return False 
        try : 
            cursor= connection.cursor()
            cursor.execute("""
                            INSERT INTO accounts (account_number,name,pin,balance)
                            VALUES (%s,%s,%s,%s)
                            ON CONFLICT (account_number)
                            DO UPDATE SET name = %s,pin = %s,balance = %s
                            """,(self.__account_number,
                                 self.__name,
                                 self.__pin,
                                 self.__balance,
                                 self.__name,
                                self.__pin,
                                self.__balance,)
                            )

            connection.commit()
            cursor.close()
            return True

        except Exception as err:
            print(f"Error saving account as , {err}")
            return None

    
    def delete_from_db(self) :
               
        connection = connect_to_db()
        if not connection :
            return False 
        try : 
            cursor= connection.cursor()
            cursor.execute("DELETE FROM audit WHERE account_number = %s",(self.__account_number,))
            cursor.execute("DELETE FROM accounts WHERE account_number = %s",(self.__account_number,))

            connection.commit()
            cursor.close()
            return True

        except Exception as err:
            print(f"Error creating/Updating account as , {err}")
            return None


class Audit:
    @staticmethod
    def log_action(account_number,holder_name,action,amount = 0.0):
        connection = connect_to_db()
        if not connection :
            return False

        try : 
            cursor= connection.cursor()
            cursor.execute("""INSERT INTO
                                audit (account_number,holder_name,action,amount)
                                VALUES (%s,%s,%s,%s)""",
                                (account_number,
                                holder_name,
                                action,
                                amount,
                             ))

            connection.commit()
            cursor.close()
            return True

        except Exception as err:
            print(f"Error audit saving action as , {err}")
            return None


    @staticmethod
    def get_single_audit_logs(account_number):
        connection = connect_to_db()
        if not connection :
            return []

        try : 
            cursor= connection.cursor()
            cursor.execute("""SELECT id,holder_name,action,amount,timestamp
              FROM audit
              WHERE account_number  = %s
              ORDER BY TIMESTAMP DESC""",(account_number,)
            )

            results = cursor.fetchall()
            cursor.close()
            logs = []
            for row in results :
                logs.append({
                    "id" : row[0],
                    "holder_name" : row[1],
                    "action" : row[2],
                    "amount" : row[3],
                    "timestamp" : row[4],
                    })

            return logs

        except Exception as err:
            print(f"Error logging for {account_number} action as , {err}")
            return None


    @staticmethod
    def get_all_audit_logs():
        connection = connect_to_db()
        if not connection :
                return []
    
        try : 
            cursor= connection.cursor()
            cursor.execute("""SELECT id,holder_name,action,amount,timestamp
                  FROM audit
                  ORDER BY TIMESTAMP DESC """)
    
            results = cursor.fetchall()
            cursor.close()
            logs = []
            for row in results :
                logs.append({
                            "id" : row[0],
                            "holder_name" : row[1],
                            "action" : row[2],
                            "amount" : row[3],
                            "timestamp" : row[4],
                            })
        
                return logs
    
        except Exception as err:
            print(f"Error logging all action as , {err}")
            return None
    

    @staticmethod
    def clear_single_audit_logs(account_number):
        connection = connect_to_db()
        if not connection :
            return False

        try : 
            cursor= connection.cursor()
            cursor.execute("""DELETE FROM audit WHERE account_number  = %s ORDER BY TIMESTAMP DESC""",
                           (account_number,))

            cursor.close()
            return True

        except Exception as err:
            print(f"Error clearing  {account_number} action as , {err}")
            return False

    @staticmethod
    def clear_all_audit_logs():
        connection = connect_to_db()
        if not connection :
                return False
    
        try : 
            cursor= connection.cursor()
            cursor.execute("DELETE FROM audit ORDER BY TIMESTAMP DESC ")

            cursor.close()
            return True

        except Exception as err:
            print(f"Error clearing all action as , {err}")
            return False
    
# BANK SYSTEM
class BankSystem :
    def __init__(self) :
        initialize_tables()

    def create_account(self,name,pin):
        account = Account(name,pin)

        if account.save_to_db():
            Audit.log_action(
                account.get_account_number(),account.get_name(),"Account Created!",0.0
            )
            return account
        return None

    def read_account(self,account_number,pin):

        account = Account.load_from_db(account_number,pin)

        if account:
             Audit.log_action(account_number,account.get_name(),"Details Checked!",account.get_balance())
             return account
            
        return None

    def update_account(self,account):
        return account.save_to_db()

    def delete_account(self,account_number,pin):

        account = Account.load_from_db(account_number,pin)

        if account :
            success = account.delete_from_db()

            if success:
                Audit.log_action(account_number,account.get_name(),"Account Closed!",0.0)
                return True
            
        return False

    def deposite(self,account_number,pin,amount):
        account = Account.load_from_db(account_number,pin)

        if account and account.deposite(amount):
                if not account.save_to_db():
                    return False
                Audit.log_action(account_number,account.get_name(),"Amount Deposited!",amount)
                return True
        return False

    def withdrawn(self,account_number,pin,amount):
        account = Account.load_from_db(account_number,pin)

        if account and account.withdrawn(amount):
            if not account.save_to_db():
                return False
            Audit.log_action(account_number,account.get_name(),"Amount Withdrawn!",amount)
            return True
        return False

    def get_account_balance(self,account_number,pin) :
        account = Account.load_from_db(account_number,pin)

        if account:
             Audit.log_action(account_number,account.get_name(),"Balance Checked!",account.get_balance())
             return account.get_balance()
            
        return None

    def get_single_audit_log(self,account_number):
        return Audit.get_single_audit_logs(account_number)

    def get_all_audit_logs(self):
            return Audit.get_all_audit_logs()

    def clear_single_audit_log(self,account_number):
        return Audit.clear_single_audit_logs(account_number)

    def clear_all_audit_logs(self):
            return Audit.clear_all_audit_logs()


#Valid Amount Input
def get_valid_amount(prompt) :
    while True:
        try :
            amount = float(input(prompt)) 
            if amount <= 0 :
                print("Amount sholde be zero or greater that zero.")
                continue
            return amount
        except Exception as err :
            print("Please enter a valid amount in numbers")

# Create Account CLI Functions
def create_account_cli(bank):
    print("="*50)
    print("CREATE NEW ACCOUNT")
    print("="*50)

    name = input("Enter name : ").strip()
    if not name :
        print("Name can not be empyt or ignored.")
        input("Press enter to continue...")
        return 

    pin = input("Enter 4 diigt PIN : ").strip()
    if len(pin) != 4 or not pin.isdigit() :
        print("PIN must be 4 digti number ")
        input("Press enter to continue...")
        return 

    confirm_pin = input("Confirm your PIN : ").strip()
    if pin != confirm_pin :
        print("PIN does not match!")
        input("Press enter to continue...")
        return

    account  = bank.create_account(name,pin)
    if account :
        print(f"\nAccount successfully created")
        print(f"\nAccount Number : {account.get_account_number()}")
        print(f"PLEASE, SAVE YOUR ACCOUNT NUMBER AND PIN SECURELY.")

    else :
        print("Account creation failed")
        print("Please try again.")
        input("Press enter to continue...")

# Logged In functions
def check_balance_cli(bank,account,pin):
    print("="*50)
    print("ACCOUNT BALANCE")
    print("="*50)

    balance = bank.get_account_balance(account.get_account_number(),pin)

    if balance is not None :
        print(f"\nCurret Balance :₹{balance:.2f}  ")

    else :
        print("Error checking balance")
        print("Please try again.")
        input("Press enter to continue...")

def deposite_money_cli(bank,account,pin):
    print("="*50)
    print("DEPOSITE MONEY")
    print("="*50)

    amount = get_valid_amount("Enter Deposite amount : ₹")

    if bank.deposite(account.get_account_number(),pin,amount) :
        print(f"₹{amount:.2f} succesfully deposited")

    balance = bank.get_account_balance(account.get_account_number(),pin)

    if balance is not None :
        print(f"\nCurret Balance :₹{balance:.2f}  ")

    else :
        print("Error depositing amount")
        print("Please try again.")
        input("Press enter to continue...")

def withdraw_money_cli(bank,account,pin):
    print("="*50)
    print("WITHDRAW MONEY")
    print("="*50)

    amount = get_valid_amount("Enter Withdraw amount : ₹")

    if bank.withdrawn(account.get_account_number(),pin,amount) :
        print(f"₹{amount:.2f} succesfully Withdrawn")

    balance = bank.get_account_balance(account.get_account_number(),pin)

    if balance is not None :
        print(f"\nCurret Balance :₹{balance:.2f}  ")

    else :
        print("Error witthdrwing money")
        print("Please try again.")
        input("Press enter to continue...")

def view_Transaction_cli(bank,account,pin):
    print("="*50)
    print("TRANSACTION HISTORY")
    print("="*50)

    logs  = bank.get_single_audit_log(account.get_account_number())
    if not logs :
        print("No transaction found")
    else: 
        for log in logs :
            print(f"{log['timestamp']}   {log['action']}   -   ₹{log['amount']: .2f}   BY   {log['holder_name']}") 
    input("Press enter to continue...")

def update_account_cli(bank,account) :
    print("="*50)
    print("UPDATE ACCOUNT DETAILS")
    print("="*50)

    new_name = input("Enter correct  name : ").strip()
    if new_name :
        account.set_name(new_name)
        if bank.update_account(account) :
             Audit.log_action(account.get_account_number(),account.get_name(),"Detail Updated!",account.get_balance())
             print("Name Upated Succesfully.")
             return 
        else :
            print("Error in updating details")
    else : 
        print("No Change is made")

    input("Press enter to continue...")

def update_account_pin_cli(bank,account,pin) :
    print("="*50)
    print("UPDATE ACCOUNT PIN ")
    print("="*50)

    new_pin = input("Enter new 4 digit PIN : ").strip()
    if len(new_pin) != 4 or not new_pin.isdigit():
        print("PIN must be a 4 digit number")
        return False
    if new_pin != input("Confirm new PIN : ").strip():
        print("PIN does not match!")
        return False

    account.set_pin_hash(new_pin)
    if bank.update_account(account):
        Audit.log_action(account.get_account_number(),account.get_name(),"PIN Updated!",account.get_balance())
        print("PIN updated successfully, you will be logged out.")
        return True
    print("Error in updating details")
    return False
    
    

def delete_account_cli(bank,account,pin):

    print("="*50)
    print("CLOSE ACCOUNT")
    print("="*50)

    option = input("Are you sure, you want to delete this account (yes/no) ? ").strip().lower()

    if option != "yes" :
        print("Account Deletion declined")
        input("Press enter to continue...")

    re_pin = input("Re-Enter 4 digit pin : ")
    if re_pin != pin:
            print("PIN did not match account not closed")
            return False
    
    if bank.delete_account(account.get_account_number(),pin) : 
        print("Account closed Succesfully")
        input("Press enter to continue...")
        return True

    print("Error Deleting and closing account")
    input("Pres enter to continue...")
    return False


# Login Account CLI Functions
def login_account_cli(bank):

    account_number = input("Enter account number : ").strip()
    if not account_number :
        print("Account number can not be empyt or ignored.")
        input("Press enter to continue...")
        return 

    pin = input("Enter 4 diigt PIN : ").strip()
    account = bank.read_account(account_number,pin)
    if not account :
        print("Wrong Credentials.")
        input("Press enter to continue...")
        return 

    confirm_pin = input("Confirm your PIN : ").strip()
    if pin != confirm_pin :
        print("PIN does not match!")
        input("Press enter to continue...")
        return

    while True :
        print("="*50)
        print(f"Welcome , {account.get_name()}!")
        print(f"Account Number : {account.get_account_number()} ")
        print("="*50)
        print("1. Check Balance")
        print("2. Deposite Balance")
        print("3. Withdraw amount")
        print("4. Transaction history")
        print("5. Update account details")
        print("6. Update account PIN")
        print("7. Close Account")
        print("0. For Exit")
        print("="*50)

        choice  = input("Enter choice -> ").strip()
        if choice == "1" :
           check_balance_cli(bank,account,pin)

        elif choice == "2" :
            deposite_money_cli(bank,account,pin)

        elif choice == "3" :
            withdraw_money_cli(bank,account,pin)
            
        elif choice == "4" :
            view_Transaction_cli(bank,account,pin)

        elif choice == "5" :
            update_account_cli(bank,account)

        elif choice == "6" :
            if update_account_pin_cli(bank,account,pin) :
              break

        elif choice == "7" :
           if  delete_account_cli(bank,account,pin) :
                 break

        elif choice == "0" :
            print("Thank you so much for using our services, do visit again")
            break
        else :
            print("Invalid choice,try again")
            input("Press enter to continue...")
        

# main menu of cli
def main_menu_cli():
    bank = BankSystem()

    while True :
        print("="*50)
        print("BANK MANAGEMENT SYSTEM")
        print("="*50)
        print("1. New Account")
        print("2. Login Account")
        # print("="*15,"ADMINS ONLY","="*15)
        # print("3. View All Audit logs")
        # print("4. View single Audit log")
        # print("5. Clear all Audit logs")
        # print("6. Clear single Audit log")
        print("0. For Exit")
        print("="*50)
        choice  = input("Enter choice -> ").strip()

        if choice == "1" :
            create_account_cli(bank)
        elif choice == "2" :
            login_account_cli(bank)
        elif choice == "0" :
            print("Thank you so much for using our services, do visit again")
            break
        else :
            print("Invalid choice,try again")
            input("Press enter to continue...")

if __name__ == "__main__" :
    main_menu_cli()
