import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import sqlite3
from datetime import datetime

# Database Layer
class Database:
    def __init__(self, db_name="banking_system.db"):
        self.conn = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()
        self.create_tables()
    
    def create_tables(self):
        # Customers table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                balance REAL DEFAULT 0.0,
                phone TEXT,
                address TEXT,
                created_date TEXT
            )
        ''')
        
        # Transactions table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                transaction_type TEXT NOT NULL,
                amount REAL NOT NULL,
                balance_after REAL NOT NULL,
                transaction_date TEXT NOT NULL,
                FOREIGN KEY (customer_id) REFERENCES customers (id)
            )
        ''')
        
        # Branches table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS branches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                branch_name TEXT NOT NULL,
                branch_code TEXT UNIQUE,
                location TEXT,
                manager TEXT
            )
        ''')
        
        # Employees table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                position TEXT,
                branch_id INTEGER,
                phone TEXT,
                salary REAL,
                FOREIGN KEY (branch_id) REFERENCES branches (id)
            )
        ''')
        
        self.conn.commit()
    
    def close(self):
        self.conn.close()

# Model Classes
class Customer:
    def __init__(self, name, balance=0.0, phone="", address="", customer_id=None):
        self.id = customer_id
        self.name = name
        self.balance = balance
        self.phone = phone
        self.address = address
        self.created_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    def save(self, db):
        if self.id is None:
            db.cursor.execute('''
                INSERT INTO customers (name, balance, phone, address, created_date)
                VALUES (?, ?, ?, ?, ?)
            ''', (self.name, self.balance, self.phone, self.address, self.created_date))
            self.id = db.cursor.lastrowid
        else:
            db.cursor.execute('''
                UPDATE customers SET name=?, balance=?, phone=?, address=?
                WHERE id=?
            ''', (self.name, self.balance, self.phone, self.address, self.id))
        db.conn.commit()
        return self.id
    
    @staticmethod
    def get_by_id(db, customer_id):
        db.cursor.execute('SELECT * FROM customers WHERE id=?', (customer_id,))
        row = db.cursor.fetchone()
        if row:
            return Customer(row[1], row[2], row[3], row[4], row[0])
        return None
    
    @staticmethod
    def get_by_name(db, name):
        db.cursor.execute('SELECT * FROM customers WHERE name LIKE ?', (f'%{name}%',))
        rows = db.cursor.fetchall()
        return [Customer(r[1], r[2], r[3], r[4], r[0]) for r in rows]
    
    @staticmethod
    def get_all(db):
        db.cursor.execute('SELECT * FROM customers')
        rows = db.cursor.fetchall()
        return [Customer(r[1], r[2], r[3], r[4], r[0]) for r in rows]
    
    def delete(self, db):
        db.cursor.execute('DELETE FROM customers WHERE id=?', (self.id,))
        db.conn.commit()
    
    def deposit(self, db, amount):
        if amount <= 0:
            return False, "Amount must be positive"
        self.balance += amount
        self.save(db)
        self._record_transaction(db, "DEPOSIT", amount)
        return True, f"Deposited ${amount:.2f}. New balance: ${self.balance:.2f}"
    
    def withdraw(self, db, amount):
        if amount <= 0:
            return False, "Amount must be positive"
        if amount > self.balance:
            return False, "Insufficient funds"
        self.balance -= amount
        self.save(db)
        self._record_transaction(db, "WITHDRAW", amount)
        return True, f"Withdrew ${amount:.2f}. New balance: ${self.balance:.2f}"
    
    def _record_transaction(self, db, trans_type, amount):
        db.cursor.execute('''
            INSERT INTO transactions (customer_id, transaction_type, amount, balance_after, transaction_date)
            VALUES (?, ?, ?, ?, ?)
        ''', (self.id, trans_type, amount, self.balance, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        db.conn.commit()
    
    @staticmethod
    def get_transactions(db, customer_id):
        db.cursor.execute('''
            SELECT transaction_type, amount, balance_after, transaction_date 
            FROM transactions WHERE customer_id=? 
            ORDER BY transaction_date DESC
        ''', (customer_id,))
        return db.cursor.fetchall()

class Branch:
    def __init__(self, branch_name, branch_code, location="", manager="", branch_id=None):
        self.id = branch_id
        self.branch_name = branch_name
        self.branch_code = branch_code
        self.location = location
        self.manager = manager
    
    def save(self, db):
        if self.id is None:
            db.cursor.execute('''
                INSERT INTO branches (branch_name, branch_code, location, manager)
                VALUES (?, ?, ?, ?)
            ''', (self.branch_name, self.branch_code, self.location, self.manager))
            self.id = db.cursor.lastrowid
        else:
            db.cursor.execute('''
                UPDATE branches SET branch_name=?, branch_code=?, location=?, manager=?
                WHERE id=?
            ''', (self.branch_name, self.branch_code, self.location, self.manager, self.id))
        db.conn.commit()
        return self.id
    
    @staticmethod
    def get_by_id(db, branch_id):
        db.cursor.execute('SELECT * FROM branches WHERE id=?', (branch_id,))
        row = db.cursor.fetchone()
        if row:
            return Branch(row[1], row[2], row[3], row[4], row[0])
        return None
    
    @staticmethod
    def get_all(db):
        db.cursor.execute('SELECT * FROM branches')
        rows = db.cursor.fetchall()
        return [Branch(r[1], r[2], r[3], r[4], r[0]) for r in rows]
    
    def delete(self, db):
        db.cursor.execute('DELETE FROM branches WHERE id=?', (self.id,))
        db.conn.commit()

class Employee:
    def __init__(self, name, position, branch_id, phone="", salary=0.0, employee_id=None):
        self.id = employee_id
        self.name = name
        self.position = position
        self.branch_id = branch_id
        self.phone = phone
        self.salary = salary
    
    def save(self, db):
        if self.id is None:
            db.cursor.execute('''
                INSERT INTO employees (name, position, branch_id, phone, salary)
                VALUES (?, ?, ?, ?, ?)
            ''', (self.name, self.position, self.branch_id, self.phone, self.salary))
            self.id = db.cursor.lastrowid
        else:
            db.cursor.execute('''
                UPDATE employees SET name=?, position=?, branch_id=?, phone=?, salary=?
                WHERE id=?
            ''', (self.name, self.position, self.branch_id, self.phone, self.salary, self.id))
        db.conn.commit()
        return self.id
    
    @staticmethod
    def get_by_id(db, employee_id):
        db.cursor.execute('SELECT * FROM employees WHERE id=?', (employee_id,))
        row = db.cursor.fetchone()
        if row:
            return Employee(row[1], row[2], row[3], row[4], row[5], row[0])
        return None
    
    @staticmethod
    def get_all(db):
        db.cursor.execute('SELECT * FROM employees')
        rows = db.cursor.fetchall()
        return [Employee(r[1], r[2], r[3], r[4], r[5], r[0]) for r in rows]
    
    def delete(self, db):
        db.cursor.execute('DELETE FROM employees WHERE id=?', (self.id,))
        db.conn.commit()

# GUI Application
class BankingSystemGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Banking System Management")
        self.root.geometry("900x600")
        self.db = Database()
        
        # Create notebook for tabs
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Create tabs
        self.create_customer_tab()
        self.create_branch_tab()
        self.create_employee_tab()
    
    def create_customer_tab(self):
        customer_frame = ttk.Frame(self.notebook)
        self.notebook.add(customer_frame, text="Customers")
        
        # Input frame
        input_frame = ttk.LabelFrame(customer_frame, text="Customer Information", padding=10)
        input_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Label(input_frame, text="Name:").grid(row=0, column=0, sticky='w', pady=5)
        self.customer_name = ttk.Entry(input_frame, width=30)
        self.customer_name.grid(row=0, column=1, pady=5, padx=5)
        
        ttk.Label(input_frame, text="Balance:").grid(row=0, column=2, sticky='w', pady=5)
        self.customer_balance = ttk.Entry(input_frame, width=20)
        self.customer_balance.grid(row=0, column=3, pady=5, padx=5)
        
        ttk.Label(input_frame, text="Phone:").grid(row=1, column=0, sticky='w', pady=5)
        self.customer_phone = ttk.Entry(input_frame, width=30)
        self.customer_phone.grid(row=1, column=1, pady=5, padx=5)
        
        ttk.Label(input_frame, text="Address:").grid(row=1, column=2, sticky='w', pady=5)
        self.customer_address = ttk.Entry(input_frame, width=20)
        self.customer_address.grid(row=1, column=3, pady=5, padx=5)
        
        # Buttons
        btn_frame = ttk.Frame(input_frame)
        btn_frame.grid(row=2, column=0, columnspan=4, pady=10)
        
        ttk.Button(btn_frame, text="Add Customer", command=self.add_customer).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Search by ID", command=self.search_customer_by_id).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Search by Name", command=self.search_customer_by_name).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Deposit", command=self.deposit_money).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Withdraw", command=self.withdraw_money).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="View History", command=self.view_transaction_history).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Refresh List", command=self.load_customers).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Delete", command=self.delete_customer).pack(side='left', padx=5)
        
        # Treeview
        tree_frame = ttk.Frame(customer_frame)
        tree_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        self.customer_tree = ttk.Treeview(tree_frame, columns=('ID', 'Name', 'Balance', 'Phone', 'Address'), show='headings')
        self.customer_tree.heading('ID', text='ID')
        self.customer_tree.heading('Name', text='Name')
        self.customer_tree.heading('Balance', text='Balance')
        self.customer_tree.heading('Phone', text='Phone')
        self.customer_tree.heading('Address', text='Address')
        
        self.customer_tree.column('ID', width=50)
        self.customer_tree.column('Name', width=150)
        self.customer_tree.column('Balance', width=100)
        self.customer_tree.column('Phone', width=120)
        self.customer_tree.column('Address', width=200)
        
        scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=self.customer_tree.yview)
        self.customer_tree.configure(yscrollcommand=scrollbar.set)
        
        self.customer_tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        self.load_customers()
    
    def create_branch_tab(self):
        branch_frame = ttk.Frame(self.notebook)
        self.notebook.add(branch_frame, text="Branches")
        
        # Input frame
        input_frame = ttk.LabelFrame(branch_frame, text="Branch Information", padding=10)
        input_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Label(input_frame, text="Branch Name:").grid(row=0, column=0, sticky='w', pady=5)
        self.branch_name = ttk.Entry(input_frame, width=30)
        self.branch_name.grid(row=0, column=1, pady=5, padx=5)
        
        ttk.Label(input_frame, text="Branch Code:").grid(row=0, column=2, sticky='w', pady=5)
        self.branch_code = ttk.Entry(input_frame, width=20)
        self.branch_code.grid(row=0, column=3, pady=5, padx=5)
        
        ttk.Label(input_frame, text="Location:").grid(row=1, column=0, sticky='w', pady=5)
        self.branch_location = ttk.Entry(input_frame, width=30)
        self.branch_location.grid(row=1, column=1, pady=5, padx=5)
        
        ttk.Label(input_frame, text="Manager:").grid(row=1, column=2, sticky='w', pady=5)
        self.branch_manager = ttk.Entry(input_frame, width=20)
        self.branch_manager.grid(row=1, column=3, pady=5, padx=5)
        
        # Buttons
        btn_frame = ttk.Frame(input_frame)
        btn_frame.grid(row=2, column=0, columnspan=4, pady=10)
        
        ttk.Button(btn_frame, text="Add Branch", command=self.add_branch).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Refresh List", command=self.load_branches).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Delete", command=self.delete_branch).pack(side='left', padx=5)
        
        # Treeview
        tree_frame = ttk.Frame(branch_frame)
        tree_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        self.branch_tree = ttk.Treeview(tree_frame, columns=('ID', 'Name', 'Code', 'Location', 'Manager'), show='headings')
        self.branch_tree.heading('ID', text='ID')
        self.branch_tree.heading('Name', text='Branch Name')
        self.branch_tree.heading('Code', text='Code')
        self.branch_tree.heading('Location', text='Location')
        self.branch_tree.heading('Manager', text='Manager')
        
        self.branch_tree.column('ID', width=50)
        self.branch_tree.column('Name', width=150)
        self.branch_tree.column('Code', width=100)
        self.branch_tree.column('Location', width=200)
        self.branch_tree.column('Manager', width=150)
        
        scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=self.branch_tree.yview)
        self.branch_tree.configure(yscrollcommand=scrollbar.set)
        
        self.branch_tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        self.load_branches()
    
    def create_employee_tab(self):
        employee_frame = ttk.Frame(self.notebook)
        self.notebook.add(employee_frame, text="Employees")
        
        # Input frame
        input_frame = ttk.LabelFrame(employee_frame, text="Employee Information", padding=10)
        input_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Label(input_frame, text="Name:").grid(row=0, column=0, sticky='w', pady=5)
        self.employee_name = ttk.Entry(input_frame, width=30)
        self.employee_name.grid(row=0, column=1, pady=5, padx=5)
        
        ttk.Label(input_frame, text="Position:").grid(row=0, column=2, sticky='w', pady=5)
        self.employee_position = ttk.Entry(input_frame, width=20)
        self.employee_position.grid(row=0, column=3, pady=5, padx=5)
        
        ttk.Label(input_frame, text="Branch ID:").grid(row=1, column=0, sticky='w', pady=5)
        self.employee_branch = ttk.Entry(input_frame, width=30)
        self.employee_branch.grid(row=1, column=1, pady=5, padx=5)
        
        ttk.Label(input_frame, text="Phone:").grid(row=1, column=2, sticky='w', pady=5)
        self.employee_phone = ttk.Entry(input_frame, width=20)
        self.employee_phone.grid(row=1, column=3, pady=5, padx=5)
        
        ttk.Label(input_frame, text="Salary:").grid(row=2, column=0, sticky='w', pady=5)
        self.employee_salary = ttk.Entry(input_frame, width=30)
        self.employee_salary.grid(row=2, column=1, pady=5, padx=5)
        
        # Buttons
        btn_frame = ttk.Frame(input_frame)
        btn_frame.grid(row=3, column=0, columnspan=4, pady=10)
        
        ttk.Button(btn_frame, text="Add Employee", command=self.add_employee).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Refresh List", command=self.load_employees).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Delete", command=self.delete_employee).pack(side='left', padx=5)
        
        # Treeview
        tree_frame = ttk.Frame(employee_frame)
        tree_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        self.employee_tree = ttk.Treeview(tree_frame, columns=('ID', 'Name', 'Position', 'Branch', 'Phone', 'Salary'), show='headings')
        self.employee_tree.heading('ID', text='ID')
        self.employee_tree.heading('Name', text='Name')
        self.employee_tree.heading('Position', text='Position')
        self.employee_tree.heading('Branch', text='Branch ID')
        self.employee_tree.heading('Phone', text='Phone')
        self.employee_tree.heading('Salary', text='Salary')
        
        self.employee_tree.column('ID', width=50)
        self.employee_tree.column('Name', width=150)
        self.employee_tree.column('Position', width=120)
        self.employee_tree.column('Branch', width=80)
        self.employee_tree.column('Phone', width=120)
        self.employee_tree.column('Salary', width=100)
        
        scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=self.employee_tree.yview)
        self.employee_tree.configure(yscrollcommand=scrollbar.set)
        
        self.employee_tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        self.load_employees()
    
    def add_customer(self):
        try:
            name = self.customer_name.get()
            balance = float(self.customer_balance.get() or 0)
            phone = self.customer_phone.get()
            address = self.customer_address.get()
            
            if not name:
                messagebox.showwarning("Warning", "Name is required!")
                return
            
            customer = Customer(name, balance, phone, address)
            customer.save(self.db)
            
            messagebox.showinfo("Success", f"Customer added with ID: {customer.id}")
            self.clear_customer_fields()
            self.load_customers()
        except ValueError:
            messagebox.showerror("Error", "Invalid balance value!")
    
    def search_customer_by_id(self):
        search_id = simpledialog.askstring("Search", "Enter Customer ID:")
        if search_id:
            try:
                customer = Customer.get_by_id(self.db, int(search_id))
                if customer:
                    self.customer_tree.delete(*self.customer_tree.get_children())
                    self.customer_tree.insert('', 'end', values=(customer.id, customer.name, f"${customer.balance:.2f}", customer.phone, customer.address))
                else:
                    messagebox.showinfo("Not Found", "Customer not found!")
            except ValueError:
                messagebox.showerror("Error", "Invalid ID format!")
    
    def search_customer_by_name(self):
        search_name = simpledialog.askstring("Search", "Enter Customer Name:")
        if search_name:
            customers = Customer.get_by_name(self.db, search_name)
            self.customer_tree.delete(*self.customer_tree.get_children())
            for c in customers:
                self.customer_tree.insert('', 'end', values=(c.id, c.name, f"${c.balance:.2f}", c.phone, c.address))
            if not customers:
                messagebox.showinfo("Not Found", "No customers found!")
    
    def delete_customer(self):
        selected = self.customer_tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a customer to delete!")
            return
        
        if messagebox.askyesno("Confirm", "Are you sure you want to delete this customer?"):
            item = self.customer_tree.item(selected[0])
            customer_id = item['values'][0]
            customer = Customer.get_by_id(self.db, customer_id)
            if customer:
                customer.delete(self.db)
                self.load_customers()
                messagebox.showinfo("Success", "Customer deleted!")
    
    def deposit_money(self):
        selected = self.customer_tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a customer!")
            return
        
        item = self.customer_tree.item(selected[0])
        customer_id = item['values'][0]
        customer = Customer.get_by_id(self.db, customer_id)
        
        if customer:
            amount_str = simpledialog.askstring("Deposit", f"Enter amount to deposit for {customer.name}:")
            if amount_str:
                try:
                    amount = float(amount_str)
                    success, message = customer.deposit(self.db, amount)
                    if success:
                        messagebox.showinfo("Success", message)
                        self.load_customers()
                    else:
                        messagebox.showerror("Error", message)
                except ValueError:
                    messagebox.showerror("Error", "Invalid amount!")
    
    def withdraw_money(self):
        selected = self.customer_tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a customer!")
            return
        
        item = self.customer_tree.item(selected[0])
        customer_id = item['values'][0]
        customer = Customer.get_by_id(self.db, customer_id)
        
        if customer:
            amount_str = simpledialog.askstring("Withdraw", f"Enter amount to withdraw for {customer.name}:\nCurrent Balance: ${customer.balance:.2f}")
            if amount_str:
                try:
                    amount = float(amount_str)
                    success, message = customer.withdraw(self.db, amount)
                    if success:
                        messagebox.showinfo("Success", message)
                        self.load_customers()
                    else:
                        messagebox.showerror("Error", message)
                except ValueError:
                    messagebox.showerror("Error", "Invalid amount!")
    
    def view_transaction_history(self):
        selected = self.customer_tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a customer!")
            return
        
        item = self.customer_tree.item(selected[0])
        customer_id = item['values'][0]
        customer = Customer.get_by_id(self.db, customer_id)
        
        if customer:
            transactions = Customer.get_transactions(self.db, customer_id)
            
            # Create a new window for transaction history
            history_window = tk.Toplevel(self.root)
            history_window.title(f"Transaction History - {customer.name}")
            history_window.geometry("700x400")
            
            # Info frame
            info_frame = ttk.Frame(history_window, padding=10)
            info_frame.pack(fill='x')
            
            ttk.Label(info_frame, text=f"Customer: {customer.name}", font=('Arial', 12, 'bold')).pack(anchor='w')
            ttk.Label(info_frame, text=f"Current Balance: ${customer.balance:.2f}", font=('Arial', 11)).pack(anchor='w')
            
            # Treeview for transactions
            tree_frame = ttk.Frame(history_window)
            tree_frame.pack(fill='both', expand=True, padx=10, pady=10)
            
            trans_tree = ttk.Treeview(tree_frame, columns=('Type', 'Amount', 'Balance After', 'Date'), show='headings')
            trans_tree.heading('Type', text='Type')
            trans_tree.heading('Amount', text='Amount')
            trans_tree.heading('Balance After', text='Balance After')
            trans_tree.heading('Date', text='Date')
            
            trans_tree.column('Type', width=100)
            trans_tree.column('Amount', width=120)
            trans_tree.column('Balance After', width=150)
            trans_tree.column('Date', width=180)
            
            scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=trans_tree.yview)
            trans_tree.configure(yscrollcommand=scrollbar.set)
            
            trans_tree.pack(side='left', fill='both', expand=True)
            scrollbar.pack(side='right', fill='y')
            
            # Populate transactions
            for trans in transactions:
                trans_tree.insert('', 'end', values=(trans[0], f"${trans[1]:.2f}", f"${trans[2]:.2f}", trans[3]))
            
            if not transactions:
                ttk.Label(history_window, text="No transactions found", font=('Arial', 10)).pack(pady=20)
    
    def add_branch(self):
        try:
            name = self.branch_name.get()
            code = self.branch_code.get()
            location = self.branch_location.get()
            manager = self.branch_manager.get()
            
            if not name or not code:
                messagebox.showwarning("Warning", "Branch name and code are required!")
                return
            
            branch = Branch(name, code, location, manager)
            branch.save(self.db)
            
            messagebox.showinfo("Success", f"Branch added with ID: {branch.id}")
            self.clear_branch_fields()
            self.load_branches()
        except Exception as e:
            messagebox.showerror("Error", f"Error adding branch: {str(e)}")
    
    def delete_branch(self):
        selected = self.branch_tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a branch to delete!")
            return
        
        if messagebox.askyesno("Confirm", "Are you sure you want to delete this branch?"):
            item = self.branch_tree.item(selected[0])
            branch_id = item['values'][0]
            branch = Branch.get_by_id(self.db, branch_id)
            if branch:
                branch.delete(self.db)
                self.load_branches()
                messagebox.showinfo("Success", "Branch deleted!")
    
    def add_employee(self):
        try:
            name = self.employee_name.get()
            position = self.employee_position.get()
            branch_id = int(self.employee_branch.get() or 0)
            phone = self.employee_phone.get()
            salary = float(self.employee_salary.get() or 0)
            
            if not name:
                messagebox.showwarning("Warning", "Name is required!")
                return
            
            employee = Employee(name, position, branch_id, phone, salary)
            employee.save(self.db)
            
            messagebox.showinfo("Success", f"Employee added with ID: {employee.id}")
            self.clear_employee_fields()
            self.load_employees()
        except ValueError:
            messagebox.showerror("Error", "Invalid branch ID or salary value!")
    
    def delete_employee(self):
        selected = self.employee_tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select an employee to delete!")
            return
        
        if messagebox.askyesno("Confirm", "Are you sure you want to delete this employee?"):
            item = self.employee_tree.item(selected[0])
            employee_id = item['values'][0]
            employee = Employee.get_by_id(self.db, employee_id)
            if employee:
                employee.delete(self.db)
                self.load_employees()
                messagebox.showinfo("Success", "Employee deleted!")
    
    def load_customers(self):
        self.customer_tree.delete(*self.customer_tree.get_children())
        customers = Customer.get_all(self.db)
        for c in customers:
            self.customer_tree.insert('', 'end', values=(c.id, c.name, c.balance, c.phone, c.address))
    
    def load_branches(self):
        self.branch_tree.delete(*self.branch_tree.get_children())
        branches = Branch.get_all(self.db)
        for b in branches:
            self.branch_tree.insert('', 'end', values=(b.id, b.branch_name, b.branch_code, b.location, b.manager))
    
    def load_employees(self):
        self.employee_tree.delete(*self.employee_tree.get_children())
        employees = Employee.get_all(self.db)
        for e in employees:
            self.employee_tree.insert('', 'end', values=(e.id, e.name, e.position, e.branch_id, e.phone, e.salary))
    
    def clear_customer_fields(self):
        self.customer_name.delete(0, 'end')
        self.customer_balance.delete(0, 'end')
        self.customer_phone.delete(0, 'end')
        self.customer_address.delete(0, 'end')
    
    def clear_branch_fields(self):
        self.branch_name.delete(0, 'end')
        self.branch_code.delete(0, 'end')
        self.branch_location.delete(0, 'end')
        self.branch_manager.delete(0, 'end')
    
    def clear_employee_fields(self):
        self.employee_name.delete(0, 'end')
        self.employee_position.delete(0, 'end')
        self.employee_branch.delete(0, 'end')
        self.employee_phone.delete(0, 'end')
        self.employee_salary.delete(0, 'end')
    
    def __del__(self):
        self.db.close()

# Main application
if __name__ == "__main__":
    root = tk.Tk()
    app = BankingSystemGUI(root)
    root.mainloop()