import tkinter as tk
from tkinter import ttk, messagebox
import pyrebase
import firebase_admin
from datetime import datetime
from firebase_admin import credentials, firestore

# Firebase Pyrebase config
firebaseConfig = {
    "apiKey": "AIzaSyCbBG25ujH4doGM7sllc5zzdTBTq3VnQqQ",
    "authDomain": "staj-50eb9.firebaseapp.com",
    "projectId": "staj-50eb9",
    "storageBucket": "staj-50eb9.firebasestorage.app",
    "messagingSenderId": "205099739819",
    "appId": "1:205099739819:web:f51fc5ebac7dec8125e5ee",
    "measurementId": "G-3SQEX9QR38",
    "databaseURL": ""
}

# Firestore için admin SDK başlatma
cred = credentials.Certificate("C:\\Users\\Home\\Desktop\\staj-50eb9-firebase-adminsdk-fbsvc-29e4e3d303.json")
firebase_admin.initialize_app(cred)
fs_db = firestore.client()

# Pyrebase ile authentication
firebase = pyrebase.initialize_app(firebaseConfig)
auth = firebase.auth()
current_user_uid = None
current_user_email = None
def log_kaydet(islem_tipi, yapan_uid, hedef_arac_id,yapan_email):
    try:
        log_verisi = {
            "islem": islem_tipi,
            "yapan": yapan_uid,
            "yapan_email": yapan_email,
            "hedef_arac": hedef_arac_id,
            "zaman": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        fs_db.collection("loglar").add(log_verisi)
    except Exception as e:
        print(f"Log kaydedilirken hata oluştu: {e}")

def super_admin():
    panel = tk.Toplevel()
    panel.title("Araç Listesi")
    panel.geometry("700x450")

    try:
        araclar_ref = fs_db.collection("araçlar")
        docs = list(araclar_ref.stream())

        if not docs:
            messagebox.showinfo("Bilgi", "Araç verisi bulunamadı.")
            return

        tum_alanlar = set()
        for doc in docs:
            data = doc.to_dict()
            for alan in data.keys():
                tum_alanlar.add(alan)

        tum_alanlar = ["ID"] + sorted(tum_alanlar)

        tree = ttk.Treeview(panel, columns=tum_alanlar, show="headings", selectmode="browse")
        tree.pack(fill=tk.BOTH, expand=True)

        for col in tum_alanlar:
            tree.heading(col, text=col)
            tree.column(col, width=100, anchor=tk.CENTER)

        for doc in docs:
            data = doc.to_dict()
            row = [doc.id] + [data.get(col, "") for col in tum_alanlar[1:]]
            tree.insert("", tk.END, values=row)

        def durum_guncelle():
            secim = tree.selection()
            if not secim:
                messagebox.showwarning("Uyarı", "Lütfen bir araç seçin.")
                return
            secilen = secim[0]
            values = tree.item(secilen, "values")
            doc_id = values[0]

            try:
                doc_ref = fs_db.collection("araçlar").document(doc_id)
                doc = doc_ref.get()
                if not doc.exists:
                    messagebox.showerror("Hata", "Araç verisi bulunamadı.")
                    return
                mevcut_durum = doc.to_dict().get("Durum", "")
                if mevcut_durum == "talep edildi":
                    messagebox.showinfo("Bilgi", "Araç zaten talep edilmiş.")
                    return

                doc_ref.update({"Durum": "talep edildi"})
                log_kaydet("Talep Edildi", current_user_uid, doc_id,current_user_email)
                messagebox.showinfo("Başarılı", f"Araç durumu 'talep edildi' olarak güncellendi.")

                yeni_values = list(values)
                durum_indeks = tum_alanlar.index("Durum")
                yeni_values[durum_indeks] = "talep edildi"
                tree.item(secilen, values=yeni_values)

            except Exception as e:
                messagebox.showerror("Hata", f"Durum güncellenirken hata oluştu:\n{e}")
        def loglari_goster():
            log_panel = tk.Toplevel()
            log_panel.title("İşlem Logları")
            log_panel.geometry("800x400")

            try:
                log_ref = fs_db.collection("loglar").order_by("zaman", direction=firestore.Query.DESCENDING)
                logs = list(log_ref.stream())

                if not logs:
                    messagebox.showinfo("Bilgi", "Henüz log kaydı bulunamadı.")
                    return

                kolonlar = ["İşlem", "Yapan UID", "Email", "Araç ID", "Zaman"]

                tree = ttk.Treeview(log_panel, columns=kolonlar, show="headings")
                tree.pack(fill=tk.BOTH, expand=True)

                for col in kolonlar:
                    tree.heading(col, text=col)
                    tree.column(col, width=150, anchor=tk.CENTER)

                for log_doc in logs:
                    data = log_doc.to_dict()
                    zaman = data.get("zaman")
                    # Tarihi okunabilir hale getir
                    if hasattr(zaman, "strftime"):
                        zaman = zaman.strftime("%Y-%m-%d %H:%M:%S")
                    row = [
                        data.get("islem", ""),
                        data.get("yapan_uid", ""),
                        data.get("yapan_email", ""),
                        data.get("hedef_arac", ""),
                        zaman
                    ]
                    tree.insert("", tk.END, values=row)

            except Exception as e:
                messagebox.showerror("Hata", f"Loglar alınırken hata oluştu:\n{e}")
        def onayla():
            secim = tree.selection()
            if not secim:
                messagebox.showwarning("Uyarı", "Lütfen bir araç seçin.")
                return
            secilen = secim[0]
            values = tree.item(secilen, "values")
            doc_id = values[0]

            try:
                doc_ref = fs_db.collection("araçlar").document(doc_id)
                doc = doc_ref.get()
                if not doc.exists:
                    messagebox.showerror("Hata", "Araç verisi bulunamadı.")
                    return
                mevcut_durum = doc.to_dict().get("Durum", "")
                if mevcut_durum != "talep edildi":
                    messagebox.showinfo("Bilgi", "Araç zaten onaylanmış veya farklı durumda.")
                    return

                doc_ref.update({"Durum": "onaylandı"})
                log_kaydet("Onaylandı", current_user_uid, doc_id,current_user_email)
                messagebox.showinfo("Başarılı", f"Araç durumu 'onaylandı' olarak güncellendi.")

                # Sadece seçili satırı güncelle
                yeni_values = list(values)
                if "Durum" in tum_alanlar:
                    durum_indeks = tum_alanlar.index("Durum")
                    yeni_values[durum_indeks] = "onaylandı"
                    tree.item(secilen, values=yeni_values)

            except Exception as e:
                messagebox.showerror("Hata", f"Durum güncellenirken hata oluştu:\n{e}")
        def yetki_ekrani():
            panel = tk.Toplevel()
            panel.title("Kullanıcı Yetki Yönetimi")
            panel.geometry("650x500")

            kolonlar = ["UID", "Email", "Mevcut Rol"]

            tree = ttk.Treeview(panel, columns=kolonlar, show="headings", selectmode="browse")
            tree.pack(fill=tk.BOTH, expand=True, pady=10)

            for col in kolonlar:
                tree.heading(col, text=col)
                tree.column(col, width=200, anchor=tk.CENTER)

            # 🔍 Arama kutusu
            arama_frame = tk.Frame(panel)
            arama_frame.pack(pady=5)

            tk.Label(arama_frame, text="E-Posta Ara:").pack(side=tk.LEFT)
            arama_entry = tk.Entry(arama_frame, width=30)
            arama_entry.pack(side=tk.LEFT, padx=5)

            # 🎯 Veriyi yükleme fonksiyonu
            def kullanicilari_yukle(veriler):
                for item in tree.get_children():
                    tree.delete(item)

                for user in veriler:
                    data = user.to_dict()
                    uid = user.id
                    email = data.get("email", "")
                    role = data.get("role", "")
                    tree.insert("", tk.END, values=[uid, email, role])

            # 🔄 Arama filtresi
            def ara():
                aranan = arama_entry.get().strip().lower()
                if not aranan:
                    kullanicilari_yukle(tum_kullanicilar)
                    return

                filtreli = [k for k in tum_kullanicilar if aranan in k.to_dict().get("email", "").lower()]
                kullanicilari_yukle(filtreli)

            tk.Button(arama_frame, text="Ara", command=ara).pack(side=tk.LEFT)

            # 🛠 Rol değiştirme alanları
            role_label = tk.Label(panel, text="Yeni Rol Seçin:")
            role_label.pack()

            role_combobox = ttk.Combobox(panel, values=["user", "admin", "superAdmin"])
            role_combobox.pack()

            def rol_guncelle():
                secim = tree.selection()
                if not secim:
                    messagebox.showwarning("Uyarı", "Lütfen bir kullanıcı seçin.")
                    return

                yeni_rol = role_combobox.get()
                if yeni_rol not in ["user", "admin", "superAdmin"]:
                    messagebox.showwarning("Uyarı", "Lütfen geçerli bir rol seçin.")
                    return

                secilen = secim[0]
                values = tree.item(secilen, "values")
                uid = values[0]

                try:
                    doc_ref = fs_db.collection("users").document(uid)
                    doc_ref.update({"role": yeni_rol})
                    messagebox.showinfo("Başarılı", f"Kullanıcının rolü '{yeni_rol}' olarak güncellendi.")

                    # Treeview güncelle
                    yeni_values = list(values)
                    yeni_values[2] = yeni_rol
                    tree.item(secilen, values=yeni_values)

                except Exception as e:
                    messagebox.showerror("Hata", f"Rol güncellenirken hata oluştu:\n{e}")

            btn = tk.Button(panel, text="Rolü Güncelle", command=rol_guncelle)
            btn.pack(pady=10)

            # 🌐 İlk veri yükleme
            try:
                users_ref = fs_db.collection("users")
                tum_kullanicilar = list(users_ref.stream())
                kullanicilari_yukle(tum_kullanicilar)
            except Exception as e:
                messagebox.showerror("Hata", f"Kullanıcı verisi alınırken hata oluştu:\n{e}")

        def pencereyi_kapat():
            root.destroy()  # Tüm uygulamayı kapatır

        panel.protocol("WM_DELETE_WINDOW", pencereyi_kapat)

        def cikis_yap():
            entry_email.delete(0, tk.END)
            entry_password.delete(0, tk.END)
            panel.destroy()
            root.deiconify()

        def onay_bosalt():
            secim = tree.selection()
            if not secim:
                messagebox.showwarning("Uyarı", "Lütfen bir araç seçin.")
                return
            secilen = secim[0]
            values = tree.item(secilen, "values")
            doc_id = values[0]

            try:
                doc_ref = fs_db.collection("araçlar").document(doc_id)
                doc_ref.update({"Durum": "Boşta"})
                log_kaydet("Onay Boşaltıldı", current_user_uid, doc_id,current_user_email)
                messagebox.showinfo("Başarılı", "Onaylandı alanı boş yapıldı.")

                yeni_values = list(values)
                if "Durum" in tum_alanlar:
                    onay_indeks = tum_alanlar.index("Durum")
                    yeni_values[onay_indeks] = "Boşta"
                    tree.item(secilen, values=yeni_values)

            except Exception as e:
                messagebox.showerror("Hata", f"'Onaylandı' alanı boş yapılırken hata oluştu:\n{e}")

        btn_talep = tk.Button(panel, text="Talep Et", command=durum_guncelle)
        btn_talep.pack(pady=5)

        btn_onay_bosalt = tk.Button(panel, text="onaylandı Alanını Boş Yap", command=onay_bosalt)
        btn_onay_bosalt.pack(pady=5)

        btn = tk.Button(panel, text="Onaylandı Yap", command=onayla)
        btn.pack(pady=10)

        btn_loglar = tk.Button(panel, text="Logları Görüntüle", command=loglari_goster)
        btn_loglar.pack(pady=5)

        btn_yetki = tk.Button(panel, text="Yetki Yönetimi", command=yetki_ekrani)
        btn_yetki.pack(pady=5)

        btn_cikis = tk.Button(panel, text="Çıkış Yap", command=cikis_yap)
        btn_cikis.pack(pady=5)



    except Exception as e:
        messagebox.showerror("Hata", f"Veriler alınırken hata oluştu:\n{e}")
def user_panel():
    panel = tk.Toplevel()
    panel.title("Araç Listesi")
    panel.geometry("700x450")

    try:
        araclar_ref = fs_db.collection("araçlar")
        docs = list(araclar_ref.stream())

        if not docs:
            messagebox.showinfo("Bilgi", "Araç verisi bulunamadı.")
            return

        tum_alanlar = set()
        for doc in docs:
            data = doc.to_dict()
            for alan in data.keys():
                tum_alanlar.add(alan)

        tum_alanlar = ["ID"] + sorted(tum_alanlar)

        tree = ttk.Treeview(panel, columns=tum_alanlar, show="headings", selectmode="browse")
        tree.pack(fill=tk.BOTH, expand=True)

        for col in tum_alanlar:
            tree.heading(col, text=col)
            tree.column(col, width=100, anchor=tk.CENTER)

        for doc in docs:
            data = doc.to_dict()
            row = [doc.id] + [data.get(col, "") for col in tum_alanlar[1:]]
            tree.insert("", tk.END, values=row)

        def durum_guncelle():
            secim = tree.selection()
            if not secim:
                messagebox.showwarning("Uyarı", "Lütfen bir araç seçin.")
                return
            secilen = secim[0]
            values = tree.item(secilen, "values")
            doc_id = values[0]

            try:
                doc_ref = fs_db.collection("araçlar").document(doc_id)
                doc = doc_ref.get()
                if not doc.exists:
                    messagebox.showerror("Hata", "Araç verisi bulunamadı.")
                    return
                mevcut_durum = doc.to_dict().get("Durum", "")
                if mevcut_durum == "talep edildi":
                    messagebox.showinfo("Bilgi", "Araç zaten talep edilmiş.")
                    return

                doc_ref.update({"Durum": "talep edildi"})
                log_kaydet("Talep Edildi", current_user_uid, doc_id,current_user_email)
                messagebox.showinfo("Başarılı", f"Araç durumu 'talep edildi' olarak güncellendi.")

                yeni_values = list(values)
                durum_indeks = tum_alanlar.index("Durum")
                yeni_values[durum_indeks] = "talep edildi"
                tree.item(secilen, values=yeni_values)

            except Exception as e:
                messagebox.showerror("Hata", f"Durum güncellenirken hata oluştu:\n{e}")

        def pencereyi_kapat():
            root.destroy()  # Tüm uygulamayı kapatır

        panel.protocol("WM_DELETE_WINDOW", pencereyi_kapat)

        def cikis_yap():
            entry_email.delete(0, tk.END)
            entry_password.delete(0, tk.END)
            panel.destroy()
            root.deiconify()

        def onay_bosalt():
            secim = tree.selection()
            if not secim:
                messagebox.showwarning("Uyarı", "Lütfen bir araç seçin.")
                return
            secilen = secim[0]
            values = tree.item(secilen, "values")
            doc_id = values[0]

            try:
                doc_ref = fs_db.collection("araçlar").document(doc_id)
                doc_ref.update({"Durum": "Boşta"})
                log_kaydet("Onay Boşaltıldı", current_user_uid, doc_id,current_user_email)
                messagebox.showinfo("Başarılı", "Onaylandı alanı boş yapıldı.")

                yeni_values = list(values)
                if "Durum" in tum_alanlar:
                    onay_indeks = tum_alanlar.index("Durum")
                    yeni_values[onay_indeks] = "Boşta"
                    tree.item(secilen, values=yeni_values)

            except Exception as e:
                messagebox.showerror("Hata", f"'Onaylandı' alanı boş yapılırken hata oluştu:\n{e}")

        btn_talep = tk.Button(panel, text="Talep Et", command=durum_guncelle)
        btn_talep.pack(pady=5)  

        btn_onay_bosalt = tk.Button(panel, text="onaylandı Alanını Boş Yap", command=onay_bosalt)
        btn_onay_bosalt.pack(pady=5)

        btn_cikis = tk.Button(panel, text="Çıkış Yap", command=cikis_yap)
        btn_cikis.pack(pady=5)

    except Exception as e:
        messagebox.showerror("Hata", f"Veriler alınırken hata oluştu:\n{e}")


def admin_panel():
    panel = tk.Toplevel()
    panel.title("Talep Edilen Araçlar - Admin")
    panel.geometry("700x450")

    try:
        # Durumu "talep edildi" olan araçları filtreleyelim
        araclar_ref = fs_db.collection("araçlar")
        query = araclar_ref.where("Durum", "==", "talep edildi")
        docs = list(query.stream())

        if not docs:
            messagebox.showinfo("Bilgi", "Talep edilen araç bulunamadı.")
            return

        tum_alanlar = set()
        for doc in docs:
            data = doc.to_dict()
            for alan in data.keys():
                tum_alanlar.add(alan)

        tum_alanlar = ["ID"] + sorted(tum_alanlar)

        tree = ttk.Treeview(panel, columns=tum_alanlar, show="headings", selectmode="browse")
        tree.pack(fill=tk.BOTH, expand=True)

        for col in tum_alanlar:
            tree.heading(col, text=col)
            tree.column(col, width=100, anchor=tk.CENTER)

        for doc in docs:
            data = doc.to_dict()
            row = [doc.id] + [data.get(col, "") for col in tum_alanlar[1:]]
            tree.insert("", tk.END, values=row)

        def onayla():
            secim = tree.selection()
            if not secim:
                messagebox.showwarning("Uyarı", "Lütfen bir araç seçin.")
                return
            secilen = secim[0]
            values = tree.item(secilen, "values")
            doc_id = values[0]

            try:
                doc_ref = fs_db.collection("araçlar").document(doc_id)
                doc = doc_ref.get()
                if not doc.exists:
                    messagebox.showerror("Hata", "Araç verisi bulunamadı.")
                    return
                mevcut_durum = doc.to_dict().get("Durum", "")
                if mevcut_durum != "talep edildi":
                    messagebox.showinfo("Bilgi", "Araç zaten onaylanmış veya farklı durumda.")
                    return

                doc_ref.update({"Durum": "onaylandı"})
                log_kaydet("Onaylandı", current_user_uid, doc_id,current_user_email) 
                messagebox.showinfo("Başarılı", f"Araç durumu 'onaylandı' olarak güncellendi.")

                # Treeview'den satırı kaldırabiliriz ya da güncelleyebiliriz:
                tree.delete(secilen)

            except Exception as e:
                messagebox.showerror("Hata", f"Durum güncellenirken hata oluştu:\n{e}")
        def pencereyi_kapat():
            root.destroy()  # Tüm uygulamayı kapatır

        panel.protocol("WM_DELETE_WINDOW", pencereyi_kapat)

        def cikis_yap():
            entry_email.delete(0, tk.END)
            entry_password.delete(0, tk.END)
            panel.destroy()
            root.deiconify()

        btn = tk.Button(panel, text="Onaylandı Yap", command=onayla)
        btn.pack(pady=10)
        btn_cikis = tk.Button(panel, text="Çıkış Yap", command=cikis_yap)
        btn_cikis.pack(pady=5)

    except Exception as e:
        messagebox.showerror("Hata", f"Araç verisi alınırken hata oluştu:\n{e}")


def login():
    global current_user_uid, current_user_email
    email = entry_email.get()
    password = entry_password.get()
    try:
        user = auth.sign_in_with_email_and_password(email, password)
        uid = user['localId']
        current_user_uid = uid
        current_user_email = email
        doc_ref = fs_db.collection("users").document(uid)
        doc = doc_ref.get()

        if doc.exists:
            role = doc.to_dict().get("role")
            root.withdraw()
            if role == "admin":
                messagebox.showinfo("Giriş Başarılı", "Admin paneline yönlendiriliyorsunuz.")
                admin_panel()
                # Buraya admin panel fonksiyonu çağrısı gelecek
            elif role == "user":
                messagebox.showinfo("Giriş Başarılı", "Kullanıcı paneline yönlendiriliyorsunuz.")
                user_panel()
            elif role == "superAdmin":
                messagebox.showinfo("Giriş Başarılı", "superAdmin paneline yönlendiriliyorsunuz.")
                super_admin()
            else:
                messagebox.showerror("Hata", "Rol bilgisi bulunamadı.")
        else:
            messagebox.showerror("Hata", "Kullanıcı verisi bulunamadı.")
    except Exception as e:
        print(e)
        messagebox.showerror("Hata", "Giriş başarısız.")

# Tkinter GUI
root = tk.Tk()
root.title("Giriş Ekranı")
root.geometry("300x200")

tk.Label(root, text="Email:").pack()
entry_email = tk.Entry(root)
entry_email.pack()

tk.Label(root, text="Şifre:").pack()
entry_password = tk.Entry(root, show="*")
entry_password.pack()

tk.Button(root, text="Giriş Yap", command=login).pack(pady=10)

root.mainloop()
