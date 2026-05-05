# CameraPC - Programa para capturar fotos de webcam ou IP Webcam
import threading
from urllib.request import urlopen
from pathlib import Path
import datetime
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import cv2
import numpy as np

# Para IP Webcam: use /shot.jpg
DEFAULT_IP = ""
DEFAULT_PORT = ""
def make_url(ip, port):
    return f"http://{ip}:{port}/shot.jpg"
URL_SHOT = make_url(DEFAULT_IP, DEFAULT_PORT)
out_dir = Path("fotos")
out_dir.mkdir(exist_ok=True)
# Função para atualizar o status da URL
def atualizar_status_url():
    status_text = f"URL: {URL_SHOT}"
    status_var.set(status_text)

def dialogo_ip():
    top = tk.Toplevel(root)
    top.title("Configurar IP da Câmera")
    tk.Label(top, text="IP da câmera:").pack(padx=10, pady=(10,2))
    entry_ip = tk.Entry(top)
    entry_ip.insert(0, DEFAULT_IP)
    entry_ip.pack(padx=10, pady=2)
    tk.Label(top, text="Porta:").pack(padx=10, pady=(10,2))
    entry_port = tk.Entry(top)
    entry_port.insert(0, DEFAULT_PORT)
    entry_port.pack(padx=10, pady=2)

    def salvar_ip():
        ip = entry_ip.get().strip()
        port = entry_port.get().strip()
        if not ip or not port:
            messagebox.showerror("Erro", "Preencha IP e porta.")
            return
        global URL_SHOT
        URL_SHOT = make_url(ip, port)
        top.destroy()
        atualizar_status_url()
        messagebox.showinfo("Configuração", f"Endereço atualizado para: {URL_SHOT}")

    btn_salvar = tk.Button(top, text="Salvar", command=salvar_ip)
    btn_salvar.pack(pady=10)
def preview_ip_camera():
    if not URL_SHOT or URL_SHOT.endswith(':/shot.jpg'):
        messagebox.showerror("Erro", "Configure o IP e a porta da câmera antes de visualizar.")
        return
    preview = tk.Toplevel(root)
    preview.title("Preview ao vivo da Câmera IP")
    preview.geometry("800x360")
    l_video = tk.Label(preview)
    l_video.pack(fill=tk.BOTH, expand=True)
    btn_fechar = tk.Button(preview, text="Fechar", width=20, command=preview.destroy)
    btn_fechar.pack(pady=5)
#Função para atualizar o frame da câmera IP
    def atualizar_frame():
        try:
            import requests
            from io import BytesIO
            resp = requests.get(URL_SHOT, timeout=0.5, stream=True)
            if resp.status_code == 200:
                img_data = resp.content
                img_pil = Image.open(BytesIO(img_data))
                img_pil = img_pil.resize((400, 225))
                img_tk = ImageTk.PhotoImage(img_pil)
                l_video.imgtk = img_tk
                l_video.config(image=img_tk)
        except Exception:
            # Em caso de erro, não trava, só tenta de novo
            pass
        if preview.winfo_exists():
            preview.after(30, atualizar_frame)

    atualizar_frame()
    preview.protocol("WM_DELETE_WINDOW", preview.destroy)
def tirar_foto():
    # Inicia a captura em uma nova thread para não congelar a GUI
    thread = threading.Thread(target=_tirar_foto_worker)
    thread.start()

def _tirar_foto_worker():
    # Esta é a função que faz o trabalho pesado
    try:
        data = urlopen(URL_SHOT, timeout=10).read()
        fname = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S") + ".jpg"
        path = out_dir / fname
        with open(path, "wb") as f:
            f.write(data)
        # Como a GUI só pode ser atualizada pela thread principal,
        # agendamos a chamada às funções de feedback
        root.after(0, lambda: messagebox.showinfo("Foto", f"Foto salva em {path}"))
        root.after(0, lambda: mostrar_foto(path))
        
    except Exception as e:
        root.after(0, lambda: messagebox.showerror("Erro", f"Não foi possível tirar foto: {e}"))


def tirar_foto_nomeada():
    def salvar_com_nome():
        nome = entry.get().strip()
        if not nome:
            nome = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        fname = nome + ".jpg"
        top.destroy()
        # Captura e salva a foto em uma thread para não travar a interface
        def worker():
            try:
                data = urlopen(URL_SHOT, timeout=10).read()
                path = out_dir / fname
                with open(path, "wb") as f:
                    f.write(data)
                root.after(0, lambda: messagebox.showinfo("Foto", f"Foto salva em {path}"))
                root.after(0, lambda: mostrar_foto(path))
            except Exception as e:
                root.after(0, lambda: messagebox.showerror("Erro", f"Não foi possível tirar foto: {e}"))
        threading.Thread(target=worker).start()

    top = tk.Toplevel(root)
    top.title("Nomear Foto")
    tk.Label(top, text="Digite o nome da foto:").pack(padx=10, pady=5)
    entry = tk.Entry(top)
    entry.pack(padx=10, pady=5)
    entry.focus()
    tk.Button(top, text="Salvar", command=salvar_com_nome).pack(pady=10)

def tirar_foto():
    # Inicia a captura em uma nova thread para não congelar a GUI
    thread = threading.Thread(target=_tirar_foto_worker)
    thread.start()

def mostrar_foto(path=None):
    # Mostra a última foto tirada
    global img_original
    if path is None:
        fotos = sorted(out_dir.glob("*.jpg"), reverse=True)
        if not fotos:
            return
        path = fotos[0]
    try:
        img_original = Image.open(path)
        atualizar_imagem()
    except Exception as e:
        messagebox.showerror("Erro", f"Não foi possível exibir a foto: {e}")

def atualizar_imagem(event=None):
    if 'img_original' not in globals():
        return
    img = img_original.copy()
    w = lbl_img.winfo_width()
    h = lbl_img.winfo_height()
    if w < 10 or h < 10:
        w, h = 400, 300
    # Manter proporção
    orig_w, orig_h = img.size
    ratio = min(w / orig_w, h / orig_h)
    new_w = int(orig_w * ratio)
    new_h = int(orig_h * ratio)
    img = img.resize((new_w, new_h), Image.LANCZOS)
    img_tk = ImageTk.PhotoImage(img)
    lbl_img.config(image=img_tk)
    lbl_img.image = img_tk

def capturar_webcam():
    # Cria uma nova janela para o preview da webcam
    preview = tk.Toplevel(root)
    preview.title("Webcam ao vivo - Clique em Capturar para tirar foto")
    preview.geometry("1920x1080")
    l_video = tk.Label(preview)
    l_video.pack(fill=tk.BOTH, expand=True)
    btn_capturar = tk.Button(preview, text="Capturar Foto", width=20)
    btn_capturar.pack(pady=10)
    btn_fechar = tk.Button(preview, text="Fechar", width=20, command=preview.destroy)
    btn_fechar.pack(pady=5)

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        messagebox.showerror("Erro", "Webcam não detectada!")
        preview.destroy()
        return
    frame_capturado = [None]

    def atualizar_frame():
        ret, frame = cap.read()
        if not ret:
            preview.after(30, atualizar_frame)
            return
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img_pil = Image.fromarray(frame_rgb)
        img_pil = img_pil.resize((800, 450))
        img_tk = ImageTk.PhotoImage(img_pil)
        l_video.imgtk = img_tk
        l_video.config(image=img_tk)
        if frame_capturado[0] is None:
            preview.after(30, atualizar_frame)

    def capturar():
        ret, frame = cap.read()
        if not ret:
            messagebox.showerror("Erro", "Não foi possível capturar imagem da webcam!")
            return
        frame_capturado[0] = frame.copy()
        cap.release()
        preview.destroy()
        frame_rgb = cv2.cvtColor(frame_capturado[0], cv2.COLOR_BGR2RGB)
        img_pil = Image.fromarray(frame_rgb)
        fname = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S") + "_webcam.jpg"
        path = out_dir / fname
        img_pil.save(path)
        messagebox.showinfo("Foto", f"Foto da webcam salva em {path}")
        mostrar_foto(path)

    btn_capturar.config(command=capturar)
    atualizar_frame()
    preview.protocol("WM_DELETE_WINDOW", lambda: (cap.release(), preview.destroy()))

def sair():
    root.destroy()



root = tk.Tk()
root.title("CameraPC")

# Caixa de status no canto superior esquerdo
status_var = tk.StringVar()
status_label = tk.Label(root, textvariable=status_var, anchor="w", justify="left", font=("Arial", 10), bg="#006400", fg="white")
status_label.place(x=0, y=0, relwidth=1, anchor="nw")
atualizar_status_url()
btn_config_ip = tk.Button(root, text="Configurar IP da Câmera", command=dialogo_ip, width=20)
btn_config_ip.pack(pady=10)
btn_preview_ip = tk.Button(root, text="Preview Câmera IP", command=preview_ip_camera, width=20)
btn_preview_ip.pack(pady=10)
btn_tirar_nomeada = tk.Button(root, text="Tirar Foto (Nomear)", command=tirar_foto_nomeada, width=20)
btn_tirar_nomeada.pack(pady=10)
btn_tirar = tk.Button(root, text="Tirar Foto (Automático)", command=tirar_foto, width=20)
btn_tirar.pack(pady=10)
btn_mostrar = tk.Button(root, text="Mostrar Última Foto", command=lambda: mostrar_foto(), width=20)
btn_mostrar.pack(pady=10)
btn_webcam = tk.Button(root, text="Capturar Webcam", command=capturar_webcam, width=20)
btn_webcam.pack(pady=10)
btn_sair = tk.Button(root, text="Sair", command=sair, width=20)
btn_sair.pack(pady=10)
frame_img = tk.Frame(root)
frame_img.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
lbl_img = tk.Label(frame_img, bg="gray")
lbl_img.pack(fill=tk.BOTH, expand=True)

def on_resize(event):
    atualizar_imagem()

frame_img.bind('<Configure>', on_resize)

root.mainloop()