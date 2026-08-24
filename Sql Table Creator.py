import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import csv
import re

# primary window for app

class TableBuilderApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("KirbExQL")
        self.geometry("900x600")
        self.columns = []
        self.conn = None

        self._build_connection_frame()
        self._build_table_builder()

# Database connection frame

    def _build_connection_frame(self):
        frame = ttk.LabelFrame(self, text="Database Connection")
        frame.pack(fill="x", padx=8, pady=6)

        labels = ["Host", "Port", "User", "Password", "Database"]
        defaults = ["localhost", "3306", "root", "", ""]
        self.conn_vars = {}
        for i, (lab, defv) in enumerate(zip(labels, defaults)):
            ttk.Label(frame, text=lab).grid(row=0, column=2*i, padx=4, pady=6, sticky="w")
            v = tk.StringVar(value=defv)
            ent = ttk.Entry(frame, textvariable=v, show="*" if lab=="Password" else None, width=20)
            ent.grid(row=0, column=2*i+1, padx=4, pady=6)
            self.conn_vars[lab.lower()] = v

        self.connect_btn = ttk.Button(frame, text="Connect", command=self.connect_db)
        self.connect_btn.grid(row=0, column=10, padx=8)
        self.test_btn = ttk.Button(frame, text="Test", command=self.test_connection)
        self.test_btn.grid(row=0, column=11, padx=2)

#Table Definition Frame

    def _build_table_builder(self):
        frame = ttk.Frame(self)
        frame.pack(fill="both", expand=True, padx=8, pady=6)

        left = ttk.LabelFrame(frame, text="Table Definition")
        left.pack(side="left", fill="y", padx=6, pady=6)

        ttk.Label(left, text="Table name").pack(anchor="w", padx=6, pady=(6,2))
        self.table_name_var = tk.StringVar()
        ttk.Entry(left, textvariable=self.table_name_var).pack(fill="x", padx=6)

        ttk.Label(left, text="Columns").pack(anchor="w", padx=6, pady=(8,2))
        self.col_listbox = tk.Listbox(left, height=12, width=40)
        self.col_listbox.pack(padx=6, pady=4)

        col_frame = ttk.Frame(left)
        col_frame.pack(fill="x", padx=6, pady=6)
        ttk.Label(col_frame, text="Name").grid(row=0, column=0, sticky="w")
        self.col_name = tk.Entry(col_frame, width=12)
        self.col_name.grid(row=0, column=1, padx=4)

        ttk.Label(col_frame, text="Type").grid(row=0, column=2, sticky="w")
        self.col_type = ttk.Combobox(col_frame, values=["INT","VARCHAR","TEXT","DATE","DATETIME","FLOAT","DECIMAL","BOOLEAN"], width=10)
        self.col_type.current(0)
        self.col_type.grid(row=0, column=3, padx=4)

        ttk.Label(col_frame, text="Length").grid(row=0, column=4, sticky="w")
        self.col_length = tk.Entry(col_frame, width=6)
        self.col_length.grid(row=0, column=5, padx=4)

        self.notnull_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(col_frame, text="NOT NULL", variable=self.notnull_var).grid(row=1, column=1, sticky="w")
        self.pk_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(col_frame, text="Primary Key", variable=self.pk_var).grid(row=1, column=2, sticky="w")

        add_btn = ttk.Button(left, text="Add Column", command=self.add_column)
        add_btn.pack(padx=6, pady=(4,2))
        ttk.Button(left, text="Import CSV", command=self.import_csv).pack(padx=6, pady=(2,2))
        rem_btn = ttk.Button(left, text="Remove Selected", command=self.remove_column)
        rem_btn.pack(padx=6, pady=(2,8))

        right = ttk.LabelFrame(frame, text="SQL Preview / Actions")
        right.pack(side="left", fill="both", expand=True, padx=6, pady=6)

        ttk.Label(right, text="Preview").pack(anchor="w", padx=6, pady=(6,0))
        self.preview = tk.Text(right, wrap="none")
        self.preview.pack(fill="both", expand=True, padx=6, pady=6)

        actions = ttk.Frame(right)
        actions.pack(fill="x", padx=6, pady=6)
        ttk.Button(actions, text="Generate SQL", command=self.update_preview).pack(side="left", padx=4)
        ttk.Button(actions, text="Create Table", command=self.create_table).pack(side="left", padx=4)
        ttk.Button(actions, text="Save SQL...", command=self.save_sql).pack(side="left", padx=4)
        ttk.Button(actions, text="Copy SQL", command=self.copy_sql).pack(side="left", padx=4)

    def test_connection(self):
        try:
            cfg = {k: v.get() for k,v in self.conn_vars.items()}
            conn = mysql.connector.connect(host=cfg['host'], port=int(cfg['port']), user=cfg['user'], password=cfg['password'])
            conn.close()
            messagebox.showinfo("Connection Test", "Connection successful")
        except Exception as e:
            messagebox.showerror("Connection Test", f"Connection failed: {e}")

    def connect_db(self):
        try:
            cfg = {k: v.get() for k,v in self.conn_vars.items()}
            if self.conn:
                try:
                    self.conn.close()
                except: pass
            self.conn = mysql.connector.connect(host=cfg['host'], port=int(cfg['port']), user=cfg['user'], password=cfg['password'], database=cfg['database'] or None)
            messagebox.showinfo("Connected", "Connected to database")
            self.connect_btn.config(text="Reconnect")
        except Exception as e:
            messagebox.showerror("Connect", f"Failed to connect: {e}")

    def add_column(self):
        name = self.col_name.get().strip()
        ctype = self.col_type.get().strip()
        length = self.col_length.get().strip()
        if not name:
            messagebox.showwarning("Add column", "Column name is required")
            return
        col = {"name":name, "type":ctype, "length":length, "notnull":self.notnull_var.get(), "pk":self.pk_var.get()}
        self.columns.append(col)
        self._refresh_col_list()
        self.col_name.delete(0, 'end')
        self.col_length.delete(0, 'end')
        self.notnull_var.set(False)
        self.pk_var.set(False)

    def remove_column(self):
        sel = self.col_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        del self.columns[idx]
        self._refresh_col_list()

    def _refresh_col_list(self):
        self.col_listbox.delete(0, 'end')
        for c in self.columns:
            parts = [c['name'], c['type'] + (f"({c['length']})" if c['length'] else "")]
            if c['notnull']: parts.append('NOT NULL')
            if c['pk']: parts.append('PK')
            self.col_listbox.insert('end', ' '.join(parts))
        self.update_preview()

    def generate_sql(self):
        tn = self.table_name_var.get().strip()
        if not tn:
            raise ValueError("Table name is required")
        if not self.columns:
            raise ValueError("At least one column is required")
        col_defs = []
        pk_cols = []
        for c in self.columns:
            name = c['name']
            t = c['type']
            if c['length'] and t.upper() in ('VARCHAR','DECIMAL','INT'):
                type_str = f"{t}({c['length']})"
            elif c['length'] and t.upper()=='DECIMAL':
                type_str = f"DECIMAL({c['length']})"
            else:
                type_str = t
            parts = [f"`{name}` {type_str}"]
            if c['notnull']:
                parts.append('NOT NULL')
            col_defs.append(' '.join(parts))
            if c['pk']:
                pk_cols.append(f"`{name}`")
        if pk_cols:
            col_defs.append(f"PRIMARY KEY ({', '.join(pk_cols)})")
        sql = f"CREATE TABLE `{tn}` (\n  " + ",\n  ".join(col_defs) + "\n) ENGINE=InnoDB;"
        return sql

    def update_preview(self):
        try:
            sql = self.generate_sql()
        except Exception as e:
            sql = f"-- Error: {e}"
        self.preview.delete('1.0', 'end')
        self.preview.insert('1.0', sql)

    def create_table(self):
        try:
            sql = self.generate_sql()
        except Exception as e:
            messagebox.showerror("Create Table", f"Invalid table definition: {e}")
            return
        if not self.conn:
            if messagebox.askyesno("No Connection", "No DB connection. Connect now?"):
                self.connect_db()
        if not self.conn:
            return
        try:
            cur = self.conn.cursor()
            cur.execute(sql)
            self.conn.commit()
            messagebox.showinfo("Success", "Table created successfully")
        except Exception as e:
            messagebox.showerror("Execution Error", f"Failed to create table: {e}")

    def save_sql(self):
        sql = self.preview.get('1.0', 'end').strip()
        if not sql:
            messagebox.showwarning("Save SQL", "Nothing to save")
            return
        path = filedialog.asksaveasfilename(defaultextension='.sql', filetypes=[('SQL files','*.sql'),('All files','*.*')])
        if not path:
            return
        with open(path, 'w', encoding='utf-8') as f:
            f.write(sql)
        messagebox.showinfo("Saved", f"SQL saved to {path}")

    def copy_sql(self):
        sql = self.preview.get('1.0', 'end').strip()
        if not sql:
            return
        self.clipboard_clear()
        self.clipboard_append(sql)
        messagebox.showinfo("Copied", "SQL copied to clipboard")

    def import_csv(self):
        path = filedialog.askopenfilename(filetypes=[('CSV files','*.csv'),('All files','*.*')])
        if not path:
            return
        try:
            with open(path, newline='', encoding='utf-8-sig') as f:
                reader = csv.reader(f)
                headers = next(reader, None)
                if headers is None:
                    messagebox.showwarning('Import CSV', 'CSV file is empty')
                    return
                # Ask whether to replace existing columns
                replace = False
                if self.columns:
                    replace = messagebox.askyesno('Replace columns?', 'Replace existing columns with CSV headers? (Yes = Replace, No = Append)')
                if replace:
                    self.columns = []
                # sample up to 100 rows for simple type inference
                samples = []
                for i, row in enumerate(reader):
                    if i>=100:
                        break
                    samples.append(row)
                # transpose samples
                cols = [[] for _ in headers]
                for r in samples:
                    for j in range(len(headers)):
                        if j < len(r):
                            cols[j].append(r[j])
                        else:
                            cols[j].append('')
                for idx, h in enumerate(headers):
                    colname = h.strip().replace(' ', '_') or f'col_{idx+1}'
                    values = cols[idx] if cols else []
                    max_len = max((len(v) for v in values), default=0)
                    is_int = all(re.fullmatch(r"-?\d+", v) for v in values if v)
                    is_float = all(re.fullmatch(r"-?\d+(?:\.\d+)?", v) for v in values if v)
                    if is_int and values:
                        ctype = 'INT'
                        length = ''
                    elif is_float and values:
                        ctype = 'FLOAT'
                        length = ''
                    else:
                        if max_len>255:
                            ctype = 'TEXT'
                            length = ''
                        else:
                            ctype = 'VARCHAR'
                            length = str(max(max_len, min(255, 50))) if max_len>0 else '255'
                    col = {'name':colname, 'type':ctype, 'length':length, 'notnull':False, 'pk':False}
                    self.columns.append(col)
                self._refresh_col_list()
                messagebox.showinfo('Import CSV', f'Imported {len(headers)} columns from CSV')
        except Exception as e:
            messagebox.showerror('Import CSV', f'Failed to import CSV: {e}')

if __name__ == '__main__':
    app = TableBuilderApp()
    app.mainloop()
