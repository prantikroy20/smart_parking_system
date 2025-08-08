import os
import sys
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from database.connection import get_connection
    from database.crud import update_exit_time_and_fee
    database_available = True
except ImportError:
    database_available = False
    messagebox.showerror("Error", "Database modules not available. Please ensure mysql-connector-python is installed.")

class ParkingManagerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Parking System Database Manager")
        self.root.geometry("800x600")
        self.root.minsize(800, 600)
        
        # Create tabs
        self.tab_control = ttk.Notebook(root)
        
        self.tab_all = ttk.Frame(self.tab_control)
        self.tab_active = ttk.Frame(self.tab_control)
        self.tab_exit = ttk.Frame(self.tab_control)
        
        self.tab_control.add(self.tab_all, text="All Records")
        self.tab_control.add(self.tab_active, text="Active Vehicles")
        self.tab_control.add(self.tab_exit, text="Record Exit")
        
        self.tab_control.pack(expand=1, fill="both")
        
        # Setup each tab
        self.setup_all_records_tab()
        self.setup_active_vehicles_tab()
        self.setup_record_exit_tab()
        
        # Initial data load
        self.refresh_all_records()
        self.refresh_active_vehicles()
    
    def setup_all_records_tab(self):
        # Frame for controls
        control_frame = ttk.Frame(self.tab_all)
        control_frame.pack(fill="x", padx=10, pady=10)
        
        # Refresh button
        refresh_btn = ttk.Button(control_frame, text="Refresh", command=self.refresh_all_records)
        refresh_btn.pack(side="right")
        
        # Treeview for data
        columns = ("id", "plate", "slot", "entry", "exit", "fee")
        self.all_records_tree = ttk.Treeview(self.tab_all, columns=columns, show="headings")
        
        # Define headings
        self.all_records_tree.heading("id", text="ID")
        self.all_records_tree.heading("plate", text="Plate Number")
        self.all_records_tree.heading("slot", text="Slot Number")
        self.all_records_tree.heading("entry", text="Entry Time")
        self.all_records_tree.heading("exit", text="Exit Time")
        self.all_records_tree.heading("fee", text="Parking Fee")
        
        # Define columns
        self.all_records_tree.column("id", width=50)
        self.all_records_tree.column("plate", width=150)
        self.all_records_tree.column("slot", width=100)
        self.all_records_tree.column("entry", width=150)
        self.all_records_tree.column("exit", width=150)
        self.all_records_tree.column("fee", width=100)
        
        # Add scrollbar
        scrollbar = ttk.Scrollbar(self.tab_all, orient="vertical", command=self.all_records_tree.yview)
        self.all_records_tree.configure(yscrollcommand=scrollbar.set)
        
        # Pack elements
        self.all_records_tree.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        scrollbar.pack(side="right", fill="y", pady=10)
    
    def setup_active_vehicles_tab(self):
        # Frame for controls
        control_frame = ttk.Frame(self.tab_active)
        control_frame.pack(fill="x", padx=10, pady=10)
        
        # Refresh button
        refresh_btn = ttk.Button(control_frame, text="Refresh", command=self.refresh_active_vehicles)
        refresh_btn.pack(side="right")
        
        # Treeview for data
        columns = ("id", "plate", "slot", "entry", "duration")
        self.active_vehicles_tree = ttk.Treeview(self.tab_active, columns=columns, show="headings")
        
        # Define headings
        self.active_vehicles_tree.heading("id", text="ID")
        self.active_vehicles_tree.heading("plate", text="Plate Number")
        self.active_vehicles_tree.heading("slot", text="Slot Number")
        self.active_vehicles_tree.heading("entry", text="Entry Time")
        self.active_vehicles_tree.heading("duration", text="Duration")
        
        # Define columns
        self.active_vehicles_tree.column("id", width=50)
        self.active_vehicles_tree.column("plate", width=150)
        self.active_vehicles_tree.column("slot", width=100)
        self.active_vehicles_tree.column("entry", width=150)
        self.active_vehicles_tree.column("duration", width=100)
        
        # Add scrollbar
        scrollbar = ttk.Scrollbar(self.tab_active, orient="vertical", command=self.active_vehicles_tree.yview)
        self.active_vehicles_tree.configure(yscrollcommand=scrollbar.set)
        
        # Pack elements
        self.active_vehicles_tree.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        scrollbar.pack(side="right", fill="y", pady=10)
    
    def setup_record_exit_tab(self):
        # Frame for form
        form_frame = ttk.LabelFrame(self.tab_exit, text="Record Vehicle Exit")
        form_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Plate number entry
        plate_label = ttk.Label(form_frame, text="Plate Number:")
        plate_label.grid(row=0, column=0, padx=10, pady=10, sticky="w")
        
        self.plate_entry = ttk.Entry(form_frame, width=30)
        self.plate_entry.grid(row=0, column=1, padx=10, pady=10, sticky="w")
        
        # Active vehicles list
        list_label = ttk.Label(form_frame, text="Active Vehicles:")
        list_label.grid(row=1, column=0, padx=10, pady=10, sticky="nw")
        
        # Listbox with scrollbar
        list_frame = ttk.Frame(form_frame)
        list_frame.grid(row=1, column=1, padx=10, pady=10, sticky="w")
        
        self.active_list = tk.Listbox(list_frame, width=40, height=10)
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.active_list.yview)
        self.active_list.configure(yscrollcommand=scrollbar.set)
        
        self.active_list.pack(side="left", fill="both")
        scrollbar.pack(side="right", fill="y")
        
        # Bind selection event
        self.active_list.bind("<<ListboxSelect>>", self.on_active_vehicle_selected)
        
        # Submit button
        submit_btn = ttk.Button(form_frame, text="Record Exit", command=self.record_exit)
        submit_btn.grid(row=2, column=1, padx=10, pady=20, sticky="e")
        
        # Refresh active vehicles list
        self.refresh_exit_tab_list()
    
    def refresh_all_records(self):
        # Clear existing data
        for item in self.all_records_tree.get_children():
            self.all_records_tree.delete(item)
        
        if not database_available:
            return
        
        try:
            conn = get_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM vehicle_parking_log")
            rows = cursor.fetchall()
            
            for row in rows:
                # Format datetime objects
                entry_time = row[3].strftime('%Y-%m-%d %H:%M:%S') if row[3] else 'None'
                exit_time = row[4].strftime('%Y-%m-%d %H:%M:%S') if row[4] else 'None'
                
                self.all_records_tree.insert("", "end", values=(row[0], row[1], row[2], entry_time, exit_time, row[5]))
            
            cursor.close()
            conn.close()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to fetch records: {e}")
    
    def refresh_active_vehicles(self):
        # Clear existing data
        for item in self.active_vehicles_tree.get_children():
            self.active_vehicles_tree.delete(item)
        
        if not database_available:
            return
        
        try:
            conn = get_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM vehicle_parking_log WHERE exit_time IS NULL")
            rows = cursor.fetchall()
            
            now = datetime.now()
            for row in rows:
                # Calculate duration
                entry_time = row[3]
                duration_seconds = (now - entry_time).total_seconds()
                hours = int(duration_seconds // 3600)
                minutes = int((duration_seconds % 3600) // 60)
                
                duration_str = f"{hours}h {minutes}m"
                entry_time_str = entry_time.strftime('%Y-%m-%d %H:%M:%S')
                
                self.active_vehicles_tree.insert("", "end", values=(row[0], row[1], row[2], entry_time_str, duration_str))
            
            cursor.close()
            conn.close()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to fetch active vehicles: {e}")
    
    def refresh_exit_tab_list(self):
        # Clear existing data
        self.active_list.delete(0, tk.END)
        
        if not database_available:
            return
        
        try:
            conn = get_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT id, plate_number, slot_number FROM vehicle_parking_log WHERE exit_time IS NULL")
            rows = cursor.fetchall()
            
            for row in rows:
                self.active_list.insert(tk.END, f"{row[0]}: {row[1]} (Slot: {row[2]})")
            
            cursor.close()
            conn.close()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to fetch active vehicles list: {e}")
    
    def on_active_vehicle_selected(self, event):
        # Get selected item
        selection = self.active_list.curselection()
        if not selection:
            return
        
        # Extract plate number from selection
        item_text = self.active_list.get(selection[0])
        plate_number = item_text.split(":")[1].split("(Slot")[0].strip()
        
        # Set plate number in entry field
        self.plate_entry.delete(0, tk.END)
        self.plate_entry.insert(0, plate_number)
    
    def record_exit(self):
        plate_number = self.plate_entry.get().strip()
        
        if not plate_number:
            messagebox.showerror("Error", "Please enter a plate number")
            return
        
        if not database_available:
            return
        
        try:
            update_exit_time_and_fee(plate_number)
            messagebox.showinfo("Success", f"Recorded exit for vehicle with plate number: {plate_number}")
            
            # Refresh data
            self.refresh_all_records()
            self.refresh_active_vehicles()
            self.refresh_exit_tab_list()
            
            # Clear entry field
            self.plate_entry.delete(0, tk.END)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to record vehicle exit: {e}")

def main():
    root = tk.Tk()
    app = ParkingManagerApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()