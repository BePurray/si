import customtkinter as ctk
import json
import os
from CTkMessagebox import CTkMessagebox
import subprocess
import sys
import re

# ARCHIVO QUE GUARDA LOS USUARIOS
ARCHIVO_USUARIOS = "usuarios.json"

# VALIDAR FORMATO DE RUT 
def validar_formato_rut(rut):

    patron = r"^\d{2,3}\.\d{3}\.\d{3}-[\dkK]$"

    if not re.match(patron, rut):
        return False

    # VALIDAR DÍGITO VERIFICADOR
    cuerpo, dv = rut.split("-")
    dv = dv.upper()
    cuerpo = cuerpo.replace(".", "")

    suma = 0
    multiplicador = 2

    for numero in reversed(cuerpo):
        suma += int(numero) * multiplicador
        multiplicador += 1
        if multiplicador > 7:
            multiplicador = 2

    resto = suma % 11
    dv_calculado = 11 - resto

    if dv_calculado == 11:
        dv_real = "0"
    elif dv_calculado == 10:
        dv_real = "K"
    else:
        dv_real = str(dv_calculado)

    return dv == dv_real

#FUNCIONES DE ARCHIVOS
def cargar_usuarios():
    if not os.path.exists(ARCHIVO_USUARIOS):
        return {}

    try:
        with open(ARCHIVO_USUARIOS, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

# GUARDAR USUARIOS EN ARCHIVO JSON
def guardar_usuarios(usuarios):
    with open(ARCHIVO_USUARIOS, "w", encoding="utf-8") as f:
        json.dump(usuarios, f, indent=4, ensure_ascii=False)

# ABRIR ARCHIVO PYTHON USANDO SUBPROCESS
def abrir_archivo_python(nombre_archivo):
    subprocess.Popen([sys.executable, nombre_archivo])

#VENTANA PRINCIPAL
class VentanaPrincipal(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title("")
        self.geometry("400x520")
        self.resizable(False, False)

        # INICIO DE SESIÓN
        self.login_frame = ctk.CTkFrame(self, width=330, height=460, corner_radius=15)
        self.login_frame.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(self.login_frame, text="Inicio de Sesión",
                     font=("Arial", 25, "bold")).pack(pady=20)

        # RUT iNICIO DE SESIÓN
        self.login_rut = ctk.CTkEntry(self.login_frame, placeholder_text="RUT", width=250)
        self.login_rut.pack(pady=8)

        # USUARIO INICIO DE SESIÓN
        self.login_user = ctk.CTkEntry(self.login_frame, placeholder_text="Usuario", width=250)
        self.login_user.pack(pady=8)

        # CONTRASEÑA INICIO DE SESIÓN
        pass_frame = ctk.CTkFrame(self.login_frame)
        pass_frame.pack(pady=10)

        self.login_pass = ctk.CTkEntry(pass_frame, placeholder_text="Contraseña",
                                       show="*", width=200)
        self.login_pass.pack(side="left", padx=5)

        self.pass_visible = False
        self.btn_ver_login = ctk.CTkButton(pass_frame, width=50, text="Ver",
                                           command=self.toggle_password_login)
        self.btn_ver_login.pack(side="left")

        ctk.CTkButton(self.login_frame, text="Ingresar", width=250,
                      command=self.iniciar_sesion).pack(pady=15)

        ctk.CTkButton(self.login_frame, text="Registrar Usuario",
                      width=250, command=self.mostrar_registro).pack(pady=5)

        # REGISTRO 
        self.registro_frame = ctk.CTkFrame(self, width=330, height=480, corner_radius=15)

        ctk.CTkLabel(self.registro_frame, text="Registro de Usuario",
                     font=("Arial", 23, "bold")).pack(pady=15)

        # RUT REGISTRO
        self.reg_rut = ctk.CTkEntry(self.registro_frame, placeholder_text="RUT", width=250)
        self.reg_rut.pack(pady=6)

        # USUARIO
        self.reg_user = ctk.CTkEntry(self.registro_frame, placeholder_text="Usuario", width=250)
        self.reg_user.pack(pady=6)

        # CONTRASEÑA
        reg_pass_frame = ctk.CTkFrame(self.registro_frame)
        reg_pass_frame.pack(pady=10)
        self.reg_pass = ctk.CTkEntry(reg_pass_frame, placeholder_text="Contraseña",
                                     show="*", width=200)
        self.reg_pass.pack(side="left", padx=5)
        self.pass_reg_visible = False
        self.btn_ver_pass_reg = ctk.CTkButton(reg_pass_frame, width=50, text="Ver",
                                              command=self.toggle_password_registro)
        self.btn_ver_pass_reg.pack(side="left")
        
        # BOTONES REGISTRO
        ctk.CTkButton(self.registro_frame, text="Registrar", width=250,
                      command=self.registrar).pack(pady=10)
        ctk.CTkButton(self.registro_frame, text="Volver al Login",
                      width=250, command=self.mostrar_login).pack(pady=5)

    # TRANSICIÓN CONTRASEÑA INICIO DE SESIÓN
    def toggle_password_login(self):
        self.pass_visible = not self.pass_visible
        self.login_pass.configure(show="" if self.pass_visible else "*")
        self.btn_ver_login.configure(text="Ocultar" if self.pass_visible else "Ver")

    def iniciar_sesion(self):
        rut = self.login_rut.get().strip()
        usuario = self.login_user.get().strip()
        clave = self.login_pass.get().strip()

        if "" in (rut, usuario, clave):
            CTkMessagebox(title="Advertencia", message="Debes completar todos los campos.")
            return

        if not validar_formato_rut(rut):
            CTkMessagebox(
                title="Formato incorrecto",
                message="Por favor ingresa un RUT válido.\nEj: 12.345.678-K o 12.345.678-9"
            )
            return

        usuarios = cargar_usuarios()

        if usuario in usuarios:
            datos = usuarios[usuario]

            if datos["rut"] == rut and datos["password"] == clave:
                self.destroy()
                abrir_archivo_python("biblioteca.py")
                return

        CTkMessagebox(title="Error", message="Datos incorrectos.")

    # TRANSICIÓN A REGISTRO
    def mostrar_registro(self):
        self.login_frame.place_forget()
        self.registro_frame.place(relx=0.5, rely=0.5, anchor="center")

    # TRANSICIÓN DE VUELTA A LOGIN
    def mostrar_login(self):
        self.registro_frame.place_forget()
        self.login_frame.place(relx=0.5, rely=0.5, anchor="center")

    # TRANSICIÓN CONTRASEÑA REGISTRO
    def toggle_password_registro(self):
        self.pass_reg_visible = not self.pass_reg_visible
        self.reg_pass.configure(show="" if self.pass_reg_visible else "*")
        self.btn_ver_pass_reg.configure(text="Ocultar" if self.pass_reg_visible else "Ver")

    # REGISTRAR USUARIO
    def registrar(self):
        rut = self.reg_rut.get().strip()
        usuario = self.reg_user.get().strip()
        clave = self.reg_pass.get().strip()

        if "" in (rut, usuario, clave):
            CTkMessagebox(title="Advertencia", message="Todos los campos son obligatorios.")
            return

        if not validar_formato_rut(rut):
            CTkMessagebox(
                title="Formato incorrecto",
                message="RUT inválido. Usa el formato:\n12.345.678-K o 123.456.789-0"
            )
            return

        # VERIFICAR SI EL RUT O USUARIO YA EXISTEN
        usuarios = cargar_usuarios()

        for data in usuarios.values():
            if data["rut"] == rut:
                CTkMessagebox(title="Error", message="Este RUT ya está registrado.")
                return

        if usuario in usuarios:
            CTkMessagebox(title="Error", message="Este usuario ya existe.")
            return

        usuarios[usuario] = {
            "rut": rut,
            "password": clave,
            "rol": "cliente"
        }

        #VALIDAR Y GUARDAR
        guardar_usuarios(usuarios)

        CTkMessagebox(title="Listo", message="Usuario registrado correctamente.")
        self.mostrar_login()

# EJECUTAR LA APLICACIÓN
if __name__ == "__main__":
    
    # CONFIGURAR APARIENCIA DE INTERFAZ
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("green")

    # INICIAR VENTANA PRINCIPAL
    ventana = VentanaPrincipal()
    ventana.mainloop()