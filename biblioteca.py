import customtkinter as ctk
import json
import os
import secrets 
import csv
from tkinter import filedialog, messagebox, simpledialog
from PIL import Image, ImageTk
from datetime import datetime, timedelta
import re 

# Archivo donde se almacenan los datos de la biblioteca
FILENAME = "biblioteca_stock.json"

# Intervalo de guardado automático en milisegundos
AUTOSAVE_INTERVAL_MS = 2000

# Costo de multa por día de retraso en devolución
MULTA_POR_DIA = 500

# Número de días por defecto para el préstamo de un libro
DIAS_PRESTAMO = 3

# Limite máximo de libros que un cliente puede tener prestados simultáneamente
MAX_LIBROS_POR_CLIENTE = 15 

# Campos obligatorios para el registro de un libro
METADATA_FIELDS = ["ISBN", "Autor", "Editorial", "Stock"]

# Generar ID único para clientes
def generate_unique_id(existing_ids):
    while True:
        new_id = secrets.token_hex(4).upper() 
        if new_id not in existing_ids:
            return new_id

# Cargar y guardar datos completos de la biblioteca
def cargar_datos_completos():
    data_base = {
        "libros": {},
        "clientes": {},
        "prestamos": {}
    }
    if not os.path.exists(FILENAME):
        return data_base
    try:
        with open(FILENAME, 'r', encoding='utf-8') as f:
            data = json.load(f)
            data_base.update(data)
            for libro in data_base["libros"].values():
                if "reservas" not in libro:
                    libro["reservas"] = []
            return data_base
    except (json.JSONDecodeError, IOError):
        return data_base

# Guardar datos completos de la biblioteca
def guardar_datos_completos(data):
    try:
        with open(FILENAME, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
    except IOError as e:
        print(f"Error al guardar: {e}")

# Validar formato RUT
def validar_formato_rut(rut):
    rut_unformatted = rut.replace(".", "").replace("-", "")
    if not (8 <= len(rut_unformatted) <= 9):
        return False
    patron = r"^\d{1,2}\.\d{3}\.\d{3}-[\dkK]$"
    return re.match(patron, rut) is not None

# Definir números con puntos como separadores de miles
def format_stock(n):
    try:
        if isinstance(n, str): n = int(n.replace('.', ''))
        return f'{n:,}'.replace(',', '.')
    except:
        return str(n)

# Formatear fecha para mostrar
def format_date_display(date_str):
    try:
        if not date_str: return ""
        dt_obj = datetime.strptime(date_str, "%Y-%m-%d")
        return dt_obj.strftime("%d-%m-%Y")
    except ValueError:
        return date_str

# Vista de Inventario
class InventarioView(ctk.CTkFrame):
    def __init__(self, master, app_instance):
        super().__init__(master, fg_color="transparent")
        self.app = app_instance
        self.widgets = []
        self.headers = ["ISBN", "Título", "Autor", "Stock", "Disp.", "Reservas", "Acciones"]

        head_frame = ctk.CTkFrame(self, fg_color="transparent")
        head_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(head_frame, text="Gestión de Inventario", font=ctk.CTkFont(size=20, weight="bold")).pack(side="left", anchor="w")
        
        search_frame = ctk.CTkFrame(self, fg_color="transparent")
        search_frame.pack(fill="x", padx=20, pady=(0, 10))
        self.search_var = ctk.StringVar()
        self.search_var.trace("w", self.filtrar_busqueda)
        self.entry_search = ctk.CTkEntry(search_frame, placeholder_text="🔍 Buscar...", width=300, textvariable=self.search_var)
        self.entry_search.pack(side="left", anchor="w")

        self.table_frame = ctk.CTkScrollableFrame(self, label_text="Libros en Biblioteca")
        self.table_frame.pack(fill="both", expand=True, padx=20, pady=5)
        self.table_frame.grid_columnconfigure((1, 2), weight=2)
        self.table_frame.grid_columnconfigure((0, 3, 4, 5, 6), weight=1)

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(btn_frame, text="Agregar Nuevo Libro", anchor="w", command=self.abrir_panel_agregar).pack(side="left", fill="x", expand=True)

        self.refresh_view()
    
    #  Filtros de búsqueda
    def filtrar_busqueda(self, *args):
        self.refresh_view(filtro=self.search_var.get().lower())

    # Actualizar vista del inventario
    def refresh_view(self, filtro=""):
        for widget in self.widgets: widget.destroy()
        self.widgets = []
        libros = self.app.biblioteca_data["libros"]
        
        for j, header_text in enumerate(self.headers):
            label = ctk.CTkLabel(self.table_frame, text=header_text, font=ctk.CTkFont(weight="bold"), anchor="w")
            label.grid(row=0, column=j, padx=5, pady=5, sticky="ew")
            self.widgets.append(label)

        sorted_libros = sorted(libros.items(), key=lambda item: item[1].get('titulo', '').lower())
        row_idx = 1
        for titulo_key, data in sorted_libros:
            valores = [titulo_key.lower(), data.get("ISBN", "").lower(), data.get("Autor", "").lower()]
            if filtro and not any(filtro in val for val in valores): continue

            isbn = data.get("ISBN", "N/A")
            stock_total = data.get("Stock", 0)
            stock_disp = int(data.get("disponibles", 0))
            reservas = data.get("reservas", [])
            
            stock_total_formatted = format_stock(stock_total)
            stock_disp_formatted = format_stock(stock_disp)

            color_disp = "#E74C3C" if stock_disp == 0 else "#2ECC71"
            cant_reservas = f"{len(reservas)} en cola" if reservas else "-"
            
            row_data = [isbn, titulo_key, data.get("Autor", ""), stock_total_formatted, stock_disp_formatted, cant_reservas]
            
            for j, val in enumerate(row_data):
                label = ctk.CTkLabel(self.table_frame, text=str(val)[:30], text_color=color_disp if j == 4 else "white", anchor="w")
                label.grid(row=row_idx, column=j, padx=5, pady=2, sticky="ew")
                self.widgets.append(label)

            btn_frame = ctk.CTkFrame(self.table_frame, fg_color="transparent")
            btn_frame.grid(row=row_idx, column=6, padx=5, pady=2, sticky="w")
            
            btn_edit = ctk.CTkButton(btn_frame, text="editar", width=30, fg_color="#F39C12", 
                                     command=lambda t=titulo_key: self.editar_libro(t))
            btn_edit.pack(side="left", padx=2)
            self.widgets.append(btn_edit)

            if stock_disp == 0:
                btn_res = ctk.CTkButton(btn_frame, text="Reservar", width=60, fg_color="#D35400", 
                                        command=lambda t=titulo_key: self.reservar_libro(t))
                btn_res.pack(side="left", padx=2)
                self.widgets.append(btn_res)
            
            btn_del = ctk.CTkButton(btn_frame, text="X", width=30, fg_color="#C0392B", hover_color="#922B21",
                                    command=lambda t=titulo_key: self.eliminar_libro(t))
            btn_del.pack(side="left", padx=2)
            self.widgets.append(btn_del)
            self.widgets.append(btn_frame)
            
            row_idx += 1

    # Editar libro existente
    def editar_libro(self, titulo):
        libro_data = self.app.biblioteca_data["libros"].get(titulo)
        if not libro_data: return

        window = ctk.CTkToplevel(self)
        window.title(f"Editar: {titulo}")
        window.geometry("400x450")
        window.grab_set()

        ctk.CTkLabel(window, text=f"Editando: {titulo}", font=("Arial", 14, "bold")).pack(pady=(20, 10), padx=20, anchor="w")
        
        entries = {}
        campos = ["ISBN", "Autor", "Editorial", "Stock"]
        
        for field in campos:
            ctk.CTkLabel(window, text=field).pack(pady=(5, 0), padx=20, anchor="w")
            entry = ctk.CTkEntry(window, width=300)
            entry.insert(0, str(libro_data.get(field, ""))) 
            entry.pack(pady=5, padx=20, anchor="w")
            entries[field] = entry

        def guardar_cambios():
            try:
                stock_input = entries["Stock"].get().strip().replace('.', '')
                nuevo_stock_total = int(stock_input)
                if nuevo_stock_total < 0: raise ValueError
            except:
                return messagebox.showerror("Error", "El Stock debe ser un número positivo.")

            stock_anterior = int(libro_data.get("Stock", 0))
            disponible_anterior = int(libro_data.get("disponibles", 0))
            prestados_actualmente = stock_anterior - disponible_anterior
            
            if nuevo_stock_total < prestados_actualmente:
                msg = (f"Error de Integridad:\n"
                       f"Hay {prestados_actualmente} libros prestados actualmente.\n"
                       f"No puedes reducir el stock total a {nuevo_stock_total}.")
                return messagebox.showerror("Stock Inválido", msg)

            nuevo_disponible = nuevo_stock_total - prestados_actualmente

            #Actualizar datos del libro
            libro_data["ISBN"] = entries["ISBN"].get().strip()
            libro_data["Autor"] = entries["Autor"].get().strip()
            libro_data["Editorial"] = entries["Editorial"].get().strip()
            libro_data["Stock"] = nuevo_stock_total
            libro_data["disponibles"] = nuevo_disponible

            # Guardar y refrescar vista
            self.app.save_data_now()
            self.refresh_view()
            window.destroy()
            messagebox.showinfo("Éxito", "Libro actualizado correctamente.")

        ctk.CTkButton(window, text="Guardar Cambios", fg_color="#27ae60", command=guardar_cambios).pack(pady=20, padx=20, anchor="w")

    # Reservar libro cuando no hay stock disponible
    def reservar_libro(self, titulo):
        clientes_list = [f"{cid} | {d['nombre']}" for cid, d in self.app.biblioteca_data["clientes"].items()]
        if not clientes_list:
            return messagebox.showerror("Error", "No hay clientes registrados.")

        window = ctk.CTkToplevel(self)
        window.title("Reservar Libro")
        window.geometry("400x250")
        window.grab_set()
        
        ctk.CTkLabel(window, text=f"Reservar: {titulo}", font=("Arial", 14, "bold")).pack(pady=(20,10), padx=20, anchor="w")
        ctk.CTkLabel(window, text="Seleccione Cliente:").pack(pady=(5,0), padx=20, anchor="w")
        
        combo = ctk.CTkComboBox(window, values=clientes_list, width=300)
        combo.pack(pady=5, padx=20, anchor="w")
        
        # Confirmar reserva
        def confirmar_reserva():
            seleccion = combo.get()
            if not seleccion: return
            client_id = seleccion.split(" | ")[0].strip()
            
            reservas_actuales = self.app.biblioteca_data["libros"][titulo].get("reservas", [])
            if client_id in reservas_actuales:
                messagebox.showwarning("Error", "Cliente ya en cola.")
                return
            
            self.app.biblioteca_data["libros"][titulo]["reservas"].append(client_id)
            self.app.save_data_now()
            self.refresh_view()
            window.destroy()
            messagebox.showinfo("Reserva Exitosa", "Cliente añadido a la cola.")

        ctk.CTkButton(window, text="Confirmar Reserva", fg_color="#D35400", command=confirmar_reserva).pack(pady=20, padx=20, anchor="w")

    # Agregar nuevo libro al inventario
    def abrir_panel_agregar(self):
        window = ctk.CTkToplevel(self)
        window.title("Registrar Libro")
        window.geometry("400x550")
        window.grab_set()

        ctk.CTkLabel(window, text="Datos del Libro", font=("Arial", 16, "bold")).pack(pady=20, padx=20, anchor="w")
        entries = {}
        
        ctk.CTkLabel(window, text="Título del Libro *").pack(pady=(5, 0), padx=20, anchor="w")
        entry_titulo = ctk.CTkEntry(window, width=300)
        entry_titulo.pack(pady=5, padx=20, anchor="w")

        for field in METADATA_FIELDS:
            ctk.CTkLabel(window, text=f"{field} *").pack(pady=(5, 0), padx=20, anchor="w")
            entry = ctk.CTkEntry(window, width=300)
            entry.pack(pady=5, padx=20, anchor="w")
            entries[field] = entry

        # Guardar nuevo libro
        def guardar():
            titulo = entry_titulo.get().strip()
            if not titulo: return messagebox.showwarning("Error", "Título obligatorio.")
            if titulo in self.app.biblioteca_data["libros"]: return messagebox.showwarning("Error", "Libro ya existe.")

            datos = {k: v.get().strip() for k, v in entries.items()}
            
            nuevo_isbn = datos["ISBN"]
            for libro in self.app.biblioteca_data["libros"].values():
                if libro.get("ISBN") == nuevo_isbn:
                    return messagebox.showerror("Error", f"El ISBN {nuevo_isbn} ya existe en '{libro.get('titulo')}'.")

            if not datos["ISBN"] or not datos["Stock"]: return messagebox.showwarning("Error", "Faltan datos.")
            
            try:
                stock_input = datos["Stock"].replace('.', '')
                stock = int(stock_input)
                if stock < 0: raise ValueError
            except: return messagebox.showwarning("Error", "Stock inválido.")

            self.app.biblioteca_data["libros"][titulo] = {
                "titulo": titulo, "ISBN": datos["ISBN"], "Autor": datos["Autor"],
                "Editorial": datos["Editorial"], "Stock": stock, "disponibles": stock,
                "reservas": [] 
            }
            self.app.save_data_now()
            self.refresh_view()
            window.destroy()
            messagebox.showinfo("Éxito", "Libro agregado.")

        ctk.CTkButton(window, text="Guardar Libro", fg_color="#27ae60", command=guardar).pack(pady=30, padx=20, anchor="w")

    # Eliminar libro del inventario
    def eliminar_libro(self, titulo):
        data_libro = self.app.biblioteca_data["libros"].get(titulo)
        if not data_libro: return
        isbn_a_borrar = data_libro.get("ISBN")
        
        for p in self.app.biblioteca_data["prestamos"].values():
            if p.get("libro_id") == isbn_a_borrar and p.get("estado") == "activo":
                messagebox.showerror("Bloqueado", f"No puedes eliminar '{titulo}'.\nEstá prestado actualmente.")
                return

        if messagebox.askyesno("Confirmar", f"¿Eliminar '{titulo}'?"):
            del self.app.biblioteca_data["libros"][titulo]
            self.app.save_data_now()
            self.refresh_view()

# Vista de Clientes
class ClientesView(ctk.CTkFrame):
    def __init__(self, master, app_instance):
        super().__init__(master, fg_color="transparent")
        self.app = app_instance
        self.widgets = []
        self.headers = ["ID", "Nombre", "RUT", "Teléfono", "Correo", "Acción"] 

        head_frame = ctk.CTkFrame(self, fg_color="transparent")
        head_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(head_frame, text="👤 Gestión de Clientes", font=ctk.CTkFont(size=20, weight="bold")).pack(side="left", anchor="w")
        
        search_frame = ctk.CTkFrame(self, fg_color="transparent")
        search_frame.pack(fill="x", padx=20, pady=(0,10))
        self.search_var = ctk.StringVar()
        self.search_var.trace("w", self.filtrar_busqueda)
        self.entry_search = ctk.CTkEntry(search_frame, placeholder_text="🔍 Buscar...", width=300, textvariable=self.search_var)
        self.entry_search.pack(side="left", anchor="w")
        
        self.table_frame = ctk.CTkScrollableFrame(self, label_text="Clientes")
        self.table_frame.pack(fill="both", expand=True, padx=20, pady=5)
        self.table_frame.grid_columnconfigure((1, 3, 4), weight=1) 

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(btn_frame, text="Registrar Nuevo Cliente", anchor="w", command=self.abrir_panel_agregar).pack(side="left", fill="x", expand=True)

        self.refresh_view()

    # Filtros de búsqueda
    def filtrar_busqueda(self, *args):
        self.refresh_view(filtro=self.search_var.get().lower())

    # Actualizar vista de clientes
    def refresh_view(self, filtro=""):
        for widget in self.widgets: widget.destroy()
        self.widgets = []
        clientes = self.app.biblioteca_data["clientes"]
        
        for j, header_text in enumerate(self.headers):
            label = ctk.CTkLabel(self.table_frame, text=header_text, font=ctk.CTkFont(weight="bold"), anchor="w")
            label.grid(row=0, column=j, padx=5, pady=5, sticky="ew")
            self.widgets.append(label)

        sorted_clientes = sorted(clientes.items(), key=lambda item: item[1].get('nombre', '').lower())
        row_idx = 1
        for client_id, data in sorted_clientes:
            if filtro and not any(filtro in val for val in [client_id.lower(), data.get("nombre", "").lower(), data.get("rut", "").lower()]):
                continue

            label_id = ctk.CTkLabel(self.table_frame, text=client_id, fg_color="gray20", width=50, anchor="w")
            label_id.grid(row=row_idx, column=0, padx=5, pady=2, sticky="ew")
            self.widgets.append(label_id)
            
            fields = ["nombre", "rut", "telefono", "correo"]
            for j, field in enumerate(fields):
                label = ctk.CTkLabel(self.table_frame, text=str(data.get(field, "")), anchor="w")
                label.grid(row=row_idx, column=j + 1, padx=5, pady=2, sticky="ew")
                self.widgets.append(label)

            btn_frame = ctk.CTkFrame(self.table_frame, fg_color="transparent")
            btn_frame.grid(row=row_idx, column=5, padx=5, pady=2, sticky="w")
            self.widgets.append(btn_frame)
            
            btn_edit = ctk.CTkButton(btn_frame, text="editar", width=30, fg_color="#F39C12", 
                                     command=lambda i=client_id: self.editar_cliente(i))
            btn_edit.pack(side="left", padx=2)
            self.widgets.append(btn_edit)

            btn_del = ctk.CTkButton(btn_frame, text="X", width=30, fg_color="#C0392B", hover_color="#922B21",
                                    command=lambda i=client_id: self.eliminar_cliente(i))
            btn_del.pack(side="left", padx=2)
            self.widgets.append(btn_del)

            row_idx += 1

    # Editar cliente existente
    def editar_cliente(self, client_id):
        client_data = self.app.biblioteca_data["clientes"].get(client_id)
        if not client_data: return

        window = ctk.CTkToplevel(self)
        window.title(f"Editar Cliente: {client_id}")
        window.geometry("400x500")
        window.grab_set()

        ctk.CTkLabel(window, text=f"Editando: {client_data.get('nombre', '')}", font=("Arial", 14, "bold")).pack(pady=(20, 10), padx=20, anchor="w")
        
        entries = {}
        campos = [("Nombre Completo", "nombre"), ("RUT", "rut"), ("Teléfono", "telefono"), ("Correo Electrónico", "correo")]
        
        for field_display, field_key in campos:
            ctk.CTkLabel(window, text=field_display).pack(pady=(5, 0), padx=20, anchor="w")
            entry = ctk.CTkEntry(window, width=300)
            
            current_value = str(client_data.get(field_key, ""))
            entry.insert(0, current_value)
            
            if field_key == "rut":
                entry.configure(state="readonly")
            
            entry.pack(pady=5, padx=20, anchor="w")
            entries[field_key] = entry

        # Guardar cambios del cliente
        def guardar_cambios():
            nombre_completo = entries["nombre"].get().strip()
            telefono = entries["telefono"].get().strip()
            correo = entries["correo"].get().strip()
            
            if not all(c.isalpha() or c.isspace() for c in nombre_completo):
                return messagebox.showwarning("Error", "El Nombre Completo no debe contener números.")

            if not nombre_completo or not telefono:
                return messagebox.showwarning("Faltan Datos", "El Nombre Completo y Teléfono son obligatorios.")

            self.app.biblioteca_data["clientes"][client_id]["nombre"] = nombre_completo
            self.app.biblioteca_data["clientes"][client_id]["telefono"] = telefono
            self.app.biblioteca_data["clientes"][client_id]["correo"] = correo

            self.app.save_data_now()
            self.refresh_view()
            window.destroy()
            messagebox.showinfo("Éxito", "Cliente actualizado correctamente.")

        ctk.CTkButton(window, text="Guardar Cambios", fg_color="#27ae60", command=guardar_cambios).pack(pady=30, padx=20, anchor="w")

    # Agregar nuevo cliente
    def abrir_panel_agregar(self):
        window = ctk.CTkToplevel(self)
        window.title("Nuevo Cliente")
        window.geometry("400x450")
        window.grab_set()

        ctk.CTkLabel(window, text="Datos del Cliente", font=("Arial", 16, "bold")).pack(pady=20, padx=20, anchor="w")
        entries = {}
        fields_config = [("Nombre Completo", True), ("RUT", True), ("Teléfono", True), ("Correo Electrónico", False)]
        
        for f_name, mandatory in fields_config:
            text = f"{f_name} *" if mandatory else f_name
            ctk.CTkLabel(window, text=text).pack(pady=(5, 0), padx=20, anchor="w")
            entry = ctk.CTkEntry(window, width=300)
            entry.pack(pady=5, padx=20, anchor="w")
            entries[f_name] = entry

        # Guardar nuevo cliente
        def guardar():
            data = {k: v.get().strip() for k, v in entries.items()}
            nombre_completo = data["Nombre Completo"]
            rut = data["RUT"]
            correo = data["Correo Electrónico"]
            telefono = data["Teléfono"]

            if not all(c.isalpha() or c.isspace() for c in nombre_completo):
                return messagebox.showwarning("Error", "El Nombre Completo no debe contener números.")
            
            if not nombre_completo or not rut or not telefono:
                return messagebox.showwarning("Faltan Datos", "Campos obligatorios vacíos.")

            if correo and not re.match(r"[^@]+@[^@]+\.[^@]+", correo):
                return messagebox.showwarning("Error", "Formato de correo inválido.")
            if not re.match(r"^\+?\d{8,15}$", telefono):
                return messagebox.showwarning("Error", "El teléfono debe contener solo números (mínimo 8).")
            if not validar_formato_rut(rut):
                return messagebox.showerror("Error", "El RUT debe estar en formato chileno estricto (ej: 12.345.678-K).")
            
            for c in self.app.biblioteca_data["clientes"].values():
                if c.get("rut") == rut: return messagebox.showerror("Error", "RUT ya existe.")

            new_id = generate_unique_id(set(self.app.biblioteca_data["clientes"].keys()))
            self.app.biblioteca_data["clientes"][new_id] = {
                "nombre": nombre_completo, "rut": rut,
                "telefono": telefono, "correo": correo
            }
            self.app.save_data_now()
            self.refresh_view()
            window.destroy()
            messagebox.showinfo("Éxito", "Cliente registrado.")

        ctk.CTkButton(window, text="Guardar Cliente", fg_color="#27ae60", command=guardar).pack(pady=30, padx=20, anchor="w")

    # Eliminar cliente
    def eliminar_cliente(self, client_id):
        for p in self.app.biblioteca_data["prestamos"].values():
            if p.get("cliente_id") == client_id and p.get("estado") == "activo":
                messagebox.showerror("Bloqueado", "Este cliente tiene préstamos activos. Debe devolverlos primero.")
                return

        msg = f"¿Eliminar cliente {client_id}?\nSe borrará todo su historial de préstamos pasados."
        if not messagebox.askyesno("Confirmar", msg):
            return
            
        prestamos_ids = [pid for pid, p in self.app.biblioteca_data["prestamos"].items() if p.get("cliente_id") == client_id]
        
        for pid in prestamos_ids:
            del self.app.biblioteca_data["prestamos"][pid]

        del self.app.biblioteca_data["clientes"][client_id]
        self.app.save_data_now()
        self.refresh_view()
        if "historial" in self.app.views: self.app.views["historial"].refresh_view()

# Vista de Préstamos
class PrestamosView(ctk.CTkFrame):
    def __init__(self, master, app_instance):
        super().__init__(master, fg_color="transparent")
        self.app = app_instance
        self.widgets = []
        self.headers = ["ID", "Libro", "Cliente", "Vence", "Estado", "Renovar", "Devolver", "Borrar"]

        head_frame = ctk.CTkFrame(self, fg_color="transparent")
        head_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(head_frame, text="Gestión de Préstamos", font=ctk.CTkFont(size=20, weight="bold")).pack(side="left", anchor="w")
        
        search_frame = ctk.CTkFrame(self, fg_color="transparent")
        search_frame.pack(fill="x", padx=20, pady=(0,10))
        self.search_var = ctk.StringVar()
        self.search_var.trace("w", self.filtrar_busqueda)
        self.entry_search = ctk.CTkEntry(search_frame, placeholder_text="🔍 Buscar...", width=300, textvariable=self.search_var)
        self.entry_search.pack(side="left", anchor="w")
        
        self.table_frame = ctk.CTkScrollableFrame(self, label_text="Listado de Préstamos")
        self.table_frame.pack(fill="both", expand=True, padx=20, pady=5)
        self.table_frame.grid_columnconfigure((1, 2), weight=2) 

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(btn_frame, text="🛒 Nuevo Préstamo (Carrito)", anchor="w", command=self.abrir_panel_carrito).pack(side="left", fill="x", expand=True)

        self.refresh_view()

    # Filtros de búsqueda
    def filtrar_busqueda(self, *args):
        self.refresh_view(filtro=self.search_var.get().lower())

    # Actualizar vista de préstamos
    def refresh_view(self, filtro=""):
        for widget in self.widgets: widget.destroy()
        self.widgets = []
        prestamos = self.app.biblioteca_data["prestamos"]
        
        for j, header_text in enumerate(self.headers):
            label = ctk.CTkLabel(self.table_frame, text=header_text, font=ctk.CTkFont(weight="bold"), anchor="w")
            label.grid(row=0, column=j, padx=5, pady=5, sticky="ew")
            self.widgets.append(label)

        sorted_prestamos = sorted(prestamos.items(), key=lambda item: item[1].get("fecha_inicio", ""), reverse=True)
        row_idx = 1
        today = datetime.now()

        for pid, data in sorted_prestamos:
            lid = data.get("libro_id", "")
            titulo_libro = lid
            for t, d in self.app.biblioteca_data["libros"].items():
                if d.get("ISBN") == lid:
                    titulo_libro = t
                    break
            
            cid = data.get("cliente_id", "")
            c_nombre = self.app.biblioteca_data["clientes"].get(cid, {}).get("nombre", cid)

            if filtro and not any(filtro in val for val in [pid.lower(), titulo_libro.lower(), c_nombre.lower()]):
                continue

            estado = data.get("estado", "activo")
            fecha_dev = data.get("fecha_devolucion", "")
            
            is_atrasado = False
            atrasado_txt = ""
            if estado == "activo":
                try:
                    d_obj = datetime.strptime(fecha_dev, "%Y-%m-%d") 
                    if today > d_obj:
                        is_atrasado = True
                        dias = (today - d_obj).days
                        atrasado_txt = f" (ATRASADO {dias}d)"
                except: pass

            color = "#E74C3C" if is_atrasado else ("#3498db" if estado == "activo" else "#2ECC71")
            est_display = (estado.upper() + atrasado_txt) if is_atrasado else estado.upper()

            fecha_dev_display = format_date_display(fecha_dev)
            p_data = [pid, titulo_libro, c_nombre, fecha_dev_display, est_display]
            
            for j, value in enumerate(p_data):
                val_str = str(value)
                if len(val_str) > 20: val_str = val_str[:17] + "..."
                label = ctk.CTkLabel(self.table_frame, text=val_str, text_color=color if j == 4 else "white", anchor="w")
                label.grid(row=row_idx, column=j, padx=5, pady=2, sticky="ew")
                self.widgets.append(label)

            state_active = "normal" if estado == "activo" else "disabled"
            
            btn_frame = ctk.CTkFrame(self.table_frame, fg_color="transparent")
            btn_frame.grid(row=row_idx, column=5, padx=5, pady=2, sticky="w")
            
            btn_ren = ctk.CTkButton(btn_frame, text="↻", width=30, state=state_active, fg_color="#F39C12", command=lambda i=pid: self.renovar(i))
            btn_ren.pack(side="left", padx=2)
            self.widgets.append(btn_ren)

            btn_dev = ctk.CTkButton(self.table_frame, text="Devolver", width=60, state=state_active, command=lambda i=pid: self.devolver(i))
            btn_dev.grid(row=row_idx, column=6, padx=2, pady=2, sticky="w")
            self.widgets.append(btn_dev)

            btn_del = ctk.CTkButton(self.table_frame, text="X", width=30, fg_color="#C0392B", command=lambda i=pid: self.eliminar(i))
            btn_del.grid(row=row_idx, column=7, padx=5, pady=2, sticky="w")
            self.widgets.append(btn_del)
            
            self.widgets.append(btn_frame)
            row_idx += 1

    # Verificar si cliente tiene deuda
    def cliente_con_deuda(self, cid):
        now = datetime.now()
        for p in self.app.biblioteca_data["prestamos"].values():
            if p.get("cliente_id") == cid and p.get("estado") == "activo":
                try:
                    if now > datetime.strptime(p["fecha_devolucion"], "%Y-%m-%d"): return True
                except: pass
        return False

    # Abrir panel de carrito para nuevos préstamos
    def abrir_panel_carrito(self):
        window = ctk.CTkToplevel(self)
        window.title("Carrito de Préstamos")
        window.geometry("600x600")
        window.grab_set()

        stock_map = {}
        for t, d in self.app.biblioteca_data["libros"].items():
            disp = int(d.get("disponibles", 0))
            isbn = d.get("ISBN", "N/A")
            stock_map[isbn] = disp

        carrito = []
        
        ctk.CTkLabel(window, text="1. Seleccionar Cliente", font=("Arial", 14, "bold")).pack(pady=5, padx=20, anchor="w")
        clients = [f"{cid} | {d['nombre']} ({d['rut']})" for cid, d in self.app.biblioteca_data["clientes"].items()]
        if not clients: clients = ["No clientes"]
        combo_c = ctk.CTkComboBox(window, values=clients, width=400)
        combo_c.pack(pady=5, padx=20, anchor="w")

        ctk.CTkLabel(window, text="2. Agregar Libros", font=("Arial", 14, "bold")).pack(pady=(15, 5), padx=20, anchor="w")
        libros_opc = []
        for t, d in self.app.biblioteca_data["libros"].items():
            if int(d.get("disponibles", 0)) > 0:
                isbn = d.get("ISBN", "N/A")
                libros_opc.append(f"{isbn} | {t} (Disp: {d['disponibles']})")
        
        if not libros_opc: libros_opc = ["Sin stock"]
        combo_l = ctk.CTkComboBox(window, values=libros_opc, width=400)
        combo_l.pack(pady=5, padx=20, anchor="w")

        f_list = ctk.CTkScrollableFrame(window, height=200)
        f_list.pack(fill="x", padx=20, pady=10)

        # Actualizar lista de libros en el carrito
        def update_list():
            for w in f_list.winfo_children(): w.destroy()
            for idx, (isbn, tit) in enumerate(carrito):
                f = ctk.CTkFrame(f_list)
                f.pack(fill="x", pady=2)
                ctk.CTkLabel(f, text=f"{isbn} - {tit}").pack(side="left", padx=5, anchor="w")
                ctk.CTkButton(f, text="X", width=30, fg_color="red", command=lambda i=idx: remove(i)).pack(side="right", padx=5)

        def remove(idx):
            carrito.pop(idx)
            update_list()

        def add():
            sel = combo_l.get()
            if "Sin stock" in sel: return
            try:
                isbn = sel.split(" | ")[0].strip()
                tit_raw = sel.split(" | ")[1]
                tit = tit_raw.split(" (Disp:")[0].strip()
                
                in_cart_count = 0
                for i_c, _ in carrito:
                    if i_c == isbn: in_cart_count += 1
                
                real_stock = stock_map.get(isbn, 0)
                
                if in_cart_count >= real_stock:
                    messagebox.showwarning("Stock Insuficiente", f"Solo quedan {real_stock} copias de este libro.")
                    return

                carrito.append((isbn, tit))
                update_list()
            except: pass

        ctk.CTkButton(window, text="⬇ Agregar", anchor="w", command=add).pack(pady=5, padx=20, fill="x")

        def confirm():
            val_c = combo_c.get()
            if not val_c or not carrito or "No clientes" in val_c: return messagebox.showwarning("Error", "Faltan datos.")
            
            cid = val_c.split(" | ")[0].strip()
            
            prestamos_activos = 0
            for p in self.app.biblioteca_data["prestamos"].values():
                if p["cliente_id"] == cid and p["estado"] == "activo":
                    prestamos_activos += 1
            
            if prestamos_activos + len(carrito) > MAX_LIBROS_POR_CLIENTE:
                msg = (f"El cliente ya tiene {prestamos_activos} libros.\n"
                       f"Intenta llevar {len(carrito)} más.\n"
                       f"Límite: {MAX_LIBROS_POR_CLIENTE} libros.")
                return messagebox.showwarning("Límite Excedido", msg)

            if self.cliente_con_deuda(cid):
                return messagebox.showerror("BLOQUEADO", "Cliente tiene libros atrasados pendientes.")

            today = datetime.now().strftime("%Y-%m-%d")
            dev = (datetime.now() + timedelta(days=DIAS_PRESTAMO)).strftime("%Y-%m-%d") 
            
            cnt = 0
            for isbn, tit in carrito:
                ld = self.app.get_libro_data_by_isbn(isbn)
                if int(ld.get("disponibles", 0)) > 0:
                    nid = generate_unique_id(set(self.app.biblioteca_data["prestamos"].keys()))
                    self.app.biblioteca_data["prestamos"][nid] = {
                        "prestamo_id": nid, "cliente_id": cid, "libro_id": isbn,
                        "fecha_inicio": today, "fecha_devolucion": dev, "estado": "activo"
                    }
                    ld["disponibles"] = int(ld["disponibles"]) - 1
                    cnt += 1
            
            self.app.save_data_now()
            self.refresh_view()
            if "inventario" in self.app.views: self.app.views["inventario"].refresh_view()
            window.destroy()
            messagebox.showinfo("Éxito", f"{cnt} préstamos creados.")

        ctk.CTkButton(window, text="✅ Confirmar", fg_color="#27ae60", height=40, command=confirm).pack(fill="x", padx=20, pady=20)

    # Devolver libro prestado
    def devolver(self, pid):
        p = self.app.biblioteca_data["prestamos"].get(pid)
        if p and p["estado"] == "activo":
            try:
                now = datetime.now()
                f_dev = datetime.strptime(p["fecha_devolucion"], "%Y-%m-%d")
                dias = (now - f_dev).days
                if dias > 0:
                    multa = dias * MULTA_POR_DIA
                    messagebox.showwarning("ATRASO", f"Devolución atrasada {dias} días.\nMulta: ${multa}")
            except: pass

            p["estado"] = "devuelto"
            libro_data = self.app.get_libro_data_by_isbn(p["libro_id"])
            
            if libro_data:
                reservas = libro_data.get("reservas", [])
                if reservas:
                    cliente_reserva = reservas.pop(0)
                    nombre_cliente = self.app.biblioteca_data["clientes"].get(cliente_reserva, {}).get("nombre", cliente_reserva)
                    messagebox.showinfo("RESERVA ACTIVADA", f"📌 Libro reservado por:\n{nombre_cliente} ({cliente_reserva})\nStock NO aumenta.")
                else:
                    libro_data["disponibles"] = int(libro_data.get("disponibles", 0)) + 1
            
            self.app.save_data_now()
            self.refresh_view()
            if "inventario" in self.app.views: self.app.views["inventario"].refresh_view()
            if not (libro_data and libro_data.get("reservas")): messagebox.showinfo("Info", "Libro devuelto.")

    # Renovar préstamo activo
    def renovar(self, pid):
        p = self.app.biblioteca_data["prestamos"].get(pid)
        if p and p["estado"] == "activo":
            try:
                curr = datetime.strptime(p["fecha_devolucion"], "%Y-%m-%d")
                p["fecha_devolucion"] = (curr + timedelta(days=DIAS_PRESTAMO)).strftime("%Y-%m-%d")
                self.app.save_data_now()
                self.refresh_view()
                messagebox.showinfo("Renovado", f"Nueva fecha: {format_date_display(p['fecha_devolucion'])}")
            except: pass

    # Eliminar historial de préstamo
    def eliminar(self, pid):
        p = self.app.biblioteca_data["prestamos"].get(pid)
        if not p: return
        if messagebox.askyesno("Borrar", "¿Borrar historial?"):
            if p["estado"] == "activo":
                ld = self.app.get_libro_data_by_isbn(p["libro_id"])
                if ld: ld["disponibles"] = int(ld.get("disponibles", 0)) + 1
            del self.app.biblioteca_data["prestamos"][pid]
            self.app.save_data_now()
            self.refresh_view()
            if "inventario" in self.app.views: self.app.views["inventario"].refresh_view()

# Vista de Historial de Clientes
class HistorialView(ctk.CTkFrame):
    def __init__(self, master, app_instance):
        super().__init__(master, fg_color="transparent")
        self.app = app_instance
        self.widgets = []
        
        ctk.CTkLabel(self, text="📜 Historial de Cliente", font=ctk.CTkFont(size=20, weight="bold")).pack(padx=20, pady=10, anchor="w")
        
        f_sel = ctk.CTkFrame(self, fg_color="transparent")
        f_sel.pack(fill="x", padx=20)
        ctk.CTkLabel(f_sel, text="Seleccionar Cliente:").pack(side="left", padx=5)
        self.combo_clientes = ctk.CTkComboBox(f_sel, width=300, command=self.cargar)
        self.combo_clientes.pack(side="left", padx=5)
        
        self.lbl_stats = ctk.CTkLabel(self, text="", text_color="#3498db", font=("Arial", 14, "bold"))
        self.lbl_stats.pack(pady=10, anchor="w", padx=20)

        self.table_frame = ctk.CTkScrollableFrame(self, label_text="Movimientos")
        self.table_frame.pack(fill="both", expand=True, padx=20, pady=5)
        self.table_frame.grid_columnconfigure((1, 2), weight=1)
        self.headers = ["ID", "Libro", "Inicio", "Fin", "Estado"]
        self.refresh_view()

    # Actualizar vista de historial
    def refresh_view(self):
        clients = []
        for cid, d in self.app.biblioteca_data["clientes"].items():
            clients.append(f"{cid} | {d['nombre']}")
        if not clients: clients = ["No clientes"]
        self.combo_clientes.configure(values=clients)
        self.combo_clientes.set("Seleccionar...")
        for w in self.widgets: w.destroy()
        self.widgets = []
        self.lbl_stats.configure(text="")

    # Cargar historial del cliente seleccionado
    def cargar(self, choice):
        for w in self.widgets: w.destroy()
        self.widgets = []
        if "No" in choice or "Seleccionar" in choice: return
        cid = choice.split(" | ")[0].strip()
        
        for j, h in enumerate(self.headers):
            l = ctk.CTkLabel(self.table_frame, text=h, font=ctk.CTkFont(weight="bold"), anchor="w")
            l.grid(row=0, column=j, padx=5, pady=5, sticky="ew")
            self.widgets.append(l)
            
        prestamos = [ (k,v) for k,v in self.app.biblioteca_data["prestamos"].items() if v.get("cliente_id") == cid ]
        prestamos.sort(key=lambda x: x[1].get("fecha_inicio", ""), reverse=True)
        
        activos = 0
        for i, (pid, p) in enumerate(prestamos):
            row = i + 1
            est = p.get("estado", "activo")
            if est == "activo": activos += 1
            
            lid = p.get("libro_id", "")
            tit = lid
            for t, d in self.app.biblioteca_data["libros"].items():
                if d.get("ISBN") == lid:
                    tit = t
                    break
            
            col = "#E74C3C" if est == "activo" else "#2ECC71"
            
            fecha_inicio_disp = format_date_display(p.get("fecha_inicio"))
            fecha_dev_disp = format_date_display(p.get("fecha_devolucion"))

            row_data = [pid, tit, fecha_inicio_disp, fecha_dev_disp, est.upper()]
            
            for j, val in enumerate(row_data):
                l = ctk.CTkLabel(self.table_frame, text=str(val), text_color=col if j==4 else "white", anchor="w")
                l.grid(row=row, column=j, padx=5, pady=2, sticky="ew")
                self.widgets.append(l)
                
        self.lbl_stats.configure(text=f"Total: {len(prestamos)}  |  Activos: {activos}")


# Interfaz principal
class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Biblioteca")
        self.geometry("1100x700")
        self.biblioteca_data = cargar_datos_completos()
        
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.nav = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.nav.grid(row=0, column=0, sticky="nsw")
        
        ctk.CTkLabel(self.nav, text="Menú", font=("Arial", 18, "bold")).pack(pady=20, padx=10, anchor="w")
        ctk.CTkButton(self.nav, text="Inventario", anchor="w", command=lambda: self.show("inventario")).pack(fill="x", padx=10, pady=10)
        ctk.CTkButton(self.nav, text="Clientes", anchor="w", command=lambda: self.show("clientes")).pack(fill="x", padx=10, pady=10)
        ctk.CTkButton(self.nav, text="Préstamos", anchor="w", command=lambda: self.show("prestamos")).pack(fill="x", padx=10, pady=10)
        ctk.CTkButton(self.nav, text="Historial", anchor="w", fg_color="#5B2C6F", command=lambda: self.show("historial")).pack(fill="x", padx=10, pady=10)

        ctk.CTkLabel(self.nav, text="Reportes", font=("Arial", 16, "bold")).pack(pady=(30, 10), padx=10, anchor="w")
        ctk.CTkButton(self.nav, text="Exp. Inventario", anchor="w", fg_color="#117A65", command=self.exportar_inventario).pack(fill="x", padx=10, pady=5)
        ctk.CTkButton(self.nav, text="Exp. Clientes", anchor="w", fg_color="#117A65", command=self.exportar_clientes).pack(fill="x", padx=10, pady=5)
        ctk.CTkButton(self.nav, text="Exp. Préstamos", anchor="w", fg_color="#117A65", command=self.exportar_prestamos).pack(fill="x", padx=10, pady=5)
        ctk.CTkButton(self.nav, text="Backup", anchor="w", fg_color="#2E4053", command=self.backup_completo).pack(fill="x", padx=10, pady=5)

        self.views = {}
        self.views["inventario"] = InventarioView(self, self)
        self.views["clientes"] = ClientesView(self, self)
        self.views["prestamos"] = PrestamosView(self, self)
        self.views["historial"] = HistorialView(self, self)
        
        self.curr = None
        self.show("inventario")
        
        self.after(500, self.verificar_notificaciones)
        
        self.protocol("WM_DELETE_WINDOW", self.al_cerrar)
        self.after(AUTOSAVE_INTERVAL_MS, self.autosave)

    # Autosave periódico
    def autosave(self):
        self.save_data_now()
        self.after(AUTOSAVE_INTERVAL_MS, self.autosave)

    # Guardar datos al cerrar
    def al_cerrar(self):
        self.save_data_now()
        self.destroy() 

    # Cambiar vista
    def show(self, name):
        if self.curr: self.curr.grid_forget()
        self.curr = self.views[name]
        self.curr.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.curr.refresh_view()

    # Verificar notificaciones al iniciar
    def verificar_notificaciones(self):
        now = datetime.now()
        today_str = now.strftime("%Y-%m-%d")
        alerts = []

        count_vence = 0
        for p in self.biblioteca_data["prestamos"].values():
            if p["estado"] == "activo" and p["fecha_devolucion"] == today_str:
                count_vence += 1
        if count_vence > 0: alerts.append(f"⚠ {count_vence} préstamos vencen HOY.")

        count_stock = 0
        for l in self.biblioteca_data["libros"].values():
            if int(l.get("disponibles", 0)) == 0:
                count_stock += 1
        if count_stock > 0: alerts.append(f"📦 {count_stock} libros sin stock.")

        morosos = set()
        for p in self.biblioteca_data["prestamos"].values():
            if p["estado"] == "activo":
                try:
                    if now > datetime.strptime(p["fecha_devolucion"], "%Y-%m-%d"):
                        cid = p.get("cliente_id")
                        name = self.biblioteca_data["clientes"].get(cid, {}).get("nombre", cid)
                        morosos.add(name)
                except: pass
        if morosos:
            alerts.append(f"⛔ {len(morosos)} clientes con deuda.")

        # Libros disponibles con reservas
        for titulo, libro in self.biblioteca_data["libros"].items():
            if int(libro.get("disponibles", 0)) > 0 and libro.get("reservas"):
                cliente = libro["reservas"][0]
                alerts.append(f"📌 '{titulo}' disponible para {cliente}")

        # Mostrar alertas
        if alerts:
            win = ctk.CTkToplevel(self)
            win.title("Notificaciones")
            win.geometry("400x300")
            ctk.CTkLabel(win, text="Alertas del Sistema", font=("Arial", 16, "bold")).pack(pady=10, padx=20, anchor="w")
            for a in alerts:
                ctk.CTkLabel(win, text=a, text_color="#E74C3C", wraplength=350, anchor="w").pack(pady=5, padx=20, anchor="w")
            ctk.CTkButton(win, text="Entendido", command=win.destroy).pack(pady=20)

    # Obtener datos de libro por ISBN
    def get_libro_data_by_isbn(self, isbn):
        for d in self.biblioteca_data["libros"].values():
            if d.get("ISBN") == isbn: return d
        return None


    # Exportar datos
    def _export_csv(self, data_list, prefix, headers):
        default_name = f"{prefix}_{datetime.now().strftime('%Y-%m-%d')}.csv"
        file_path = filedialog.asksaveasfilename(defaultextension=".csv", initialfile=default_name, filetypes=[("CSV", "*.csv")])
        if not file_path: return
        
        try:
            with open(file_path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow(headers)
                writer.writerows(data_list)
            messagebox.showinfo("Exportar", "Guardado.")
        except Exception as e:
            messagebox.showerror("Error", f"{e}")

    # Exportar inventario de libros
    def exportar_inventario(self):
        data = []
        for t, d in self.biblioteca_data["libros"].items():
            data.append([d.get("ISBN"), t, d.get("Autor"), d.get("Editorial"), d.get("Stock"), d.get("disponibles")])
        self._export_csv(data, "inventario", ["ISBN", "Título", "Autor", "Editorial", "Stock Total", "Disponibles"])

    # Exportar datos de clientes
    def exportar_clientes(self):
        data = []
        for i, d in self.biblioteca_data["clientes"].items():
            data.append([i, d.get("nombre"), d.get("rut"), d.get("telefono"), d.get("correo")])
        self._export_csv(data, "clientes", ["ID", "Nombre", "RUT", "Teléfono", "Correo"])

    # Exportar datos de préstamos
    def exportar_prestamos(self):
        data = []
        for i, d in self.biblioteca_data["prestamos"].items():
            data.append([i, d.get("libro_id"), d.get("cliente_id"), d.get("fecha_inicio"), d.get("fecha_devolucion"), d.get("estado")])
        self._export_csv(data, "prestamos", ["ID Préstamo", "ISBN Libro", "ID Cliente", "Fecha Inicio", "Fecha Fin", "Estado"])

    # Backup completo de datos
    def backup_completo(self):
        default_name = f"backup_{datetime.now().strftime('%Y-%m-%d')}.json"
        file_path = filedialog.asksaveasfilename(defaultextension=".json", initialfile=default_name, filetypes=[("JSON", "*.json")])
        if not file_path: return
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self.biblioteca_data, f, ensure_ascii=False, indent=4)
            messagebox.showinfo("Backup", "Respaldo completado.")
        except Exception as e:
            messagebox.showerror("Error", f"{e}")

    # Guardar datos
    def save_data_now(self):
        guardar_datos_completos(self.biblioteca_data)

    # autoguardado y cierre
    def autosave(self):
        self.save_data_now()
        if self.winfo_exists():
            self.after(AUTOSAVE_INTERVAL_MS, self.autosave)

    # Cierre de la aplicación
    def al_cerrar(self):
        self.save_data_now()
        self.destroy()

# Ejecutar la aplicación
if __name__ == "__main__":
    
    #  Configurar apariencia de la app
    ctk.set_appearance_mode("dark") 
    ctk.set_default_color_theme("blue")

    # Iniciar la app
    app = App()
    app.mainloop()