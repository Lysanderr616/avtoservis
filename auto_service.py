# -*- coding: utf-8 -*-
"""
Система управления автосервисом
Запуск: py auto_service.py
Данные сохраняются в папке auto_service_data рядом с программой.
"""
import csv
import os
import shutil
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, date
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = APP_DIR / "auto_service_data"
DATA_DIR.mkdir(exist_ok=True)

FILES = {
    "clients": DATA_DIR / "clients.csv",
    "cars": DATA_DIR / "cars.csv",
    "orders": DATA_DIR / "orders.csv",
    "services": DATA_DIR / "services.csv",
    "parts": DATA_DIR / "parts.csv",
}
STATUSES = ["Принят", "Диагностика", "Выполняется", "Ожидает запчасти",
            "Готов", "Выдан клиенту", "Отменён"]
BRANDS = ["Toyota", "Hyundai", "Kia", "BMW", "Mercedes-Benz", "Volkswagen",
          "Lada", "Nissan", "Honda", "Mazda", "Lexus", "Audi", "Chevrolet",
          "Ford", "Renault", "Skoda", "Mitsubishi", "Subaru", "Другая"]
SERVICE_NAMES = ["Диагностика", "Замена масла", "Ремонт двигателя",
                 "Ремонт подвески", "Ремонт тормозов", "Шиномонтаж",
                 "Кузовные работы", "Электрические работы"]

def read_csv(key):
    path = FILES[key]
    if not path.exists():
        return []
    try:
        with path.open("r", newline="", encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))
    except (OSError, csv.Error, UnicodeError) as exc:
        messagebox.showwarning("Файл данных", f"Не удалось прочитать {path.name}:\n{exc}\nБудет открыт пустой список.")
        return []

def write_csv(key, rows, fields):
    path = FILES[key]
    try:
        with path.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
    except OSError as exc:
        messagebox.showerror("Ошибка сохранения", f"Не удалось сохранить {path.name}:\n{exc}")
        raise

CLIENT_FIELDS = ["id", "name", "phone", "email", "address", "note"]
CAR_FIELDS = ["plate", "brand", "model", "year", "color", "vin", "mileage", "owner_id"]
SERVICE_FIELDS = ["order_id", "name", "quantity", "price", "total"]
PART_FIELDS = ["order_id", "name", "article", "quantity", "price", "total"]
ORDER_FIELDS = ["number", "client_id", "car_plate", "created", "reason", "master",
                "deadline", "status", "discount", "total", "services_json",
                "parts_json", "history_json", "finished_at"]

import json

class AutoServiceApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Система управления автосервисом")
        self.root.geometry("1280x820")
        self.root.minsize(1000, 700)
        self.clients = read_csv("clients")
        self.cars = read_csv("cars")
        self.orders = read_csv("orders")
        self.services = read_csv("services")
        self.parts = read_csv("parts")
        self.edit_client_id = None
        self.edit_car_plate = None
        self.order_service_rows = []
        self.order_part_rows = []
        self.search_var = tk.StringVar()
        self.status_filter = tk.StringVar(value="Все")
        self.master_filter = tk.StringVar(value="Все")
        self.brand_filter = tk.StringVar(value="Все")
        self.min_cost_var = tk.StringVar()
        self.max_cost_var = tk.StringVar()
        self.from_date_var = tk.StringVar()
        self.to_date_var = tk.StringVar()
        self.sort_var = tk.StringVar(value="Дата")
        self._build_ui()
        self.refresh_all()
        self.update_order_number()

    def save_all(self):
        write_csv("clients", self.clients, CLIENT_FIELDS)
        write_csv("cars", self.cars, CAR_FIELDS)
        write_csv("orders", self.orders, ORDER_FIELDS)
        write_csv("services", self.services, SERVICE_FIELDS)
        write_csv("parts", self.parts, PART_FIELDS)

    def _build_ui(self):
        header = ttk.Frame(self.root, padding=(10, 8))
        header.pack(fill="x")
        ttk.Label(header, text="СИСТЕМА УПРАВЛЕНИЯ АВТОСЕРВИСОМ",
                  font=("Segoe UI", 17, "bold")).pack(side="left")
        ttk.Button(header, text="Создать резервную копию", command=self.backup).pack(side="right")

        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.client_tab = ttk.Frame(self.tabs, padding=8)
        self.car_tab = ttk.Frame(self.tabs, padding=8)
        self.order_tab = ttk.Frame(self.tabs, padding=8)
        self.orders_tab = ttk.Frame(self.tabs, padding=8)
        self.stats_tab = ttk.Frame(self.tabs, padding=8)
        self.tabs.add(self.client_tab, text="Клиенты")
        self.tabs.add(self.car_tab, text="Автомобили")
        self.tabs.add(self.order_tab, text="Оформление заказа")
        self.tabs.add(self.orders_tab, text="Список заказов и поиск")
        self.tabs.add(self.stats_tab, text="Статистика")
        self.build_clients_tab()
        self.build_cars_tab()
        self.build_order_tab()
        self.build_orders_tab()
        self.build_stats_tab()

    def make_tree(self, parent, columns, headings, widths=None, height=9):
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True)
        tree = ttk.Treeview(frame, columns=columns, show="headings", height=height)
        for i, (col, heading) in enumerate(zip(columns, headings)):
            tree.heading(col, text=heading)
            tree.column(col, width=(widths[i] if widths else 120), minwidth=70, anchor="center")
        vs = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        hs = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=vs.set, xscrollcommand=hs.set)
        tree.grid(row=0, column=0, sticky="nsew")
        vs.grid(row=0, column=1, sticky="ns")
        hs.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        return tree

    def build_clients_tab(self):
        form = ttk.LabelFrame(self.client_tab, text="Данные клиента", padding=8)
        form.pack(fill="x", pady=(0, 8))
        self.client_vars = {k: tk.StringVar() for k in ["name", "phone", "email", "address", "note"]}
        labels = [("Ф.И.О.", "name"), ("Телефон", "phone"), ("Электронная почта", "email"),
                  ("Адрес", "address"), ("Примечание", "note")]
        for i, (label, key) in enumerate(labels):
            r, c = divmod(i, 3)
            ttk.Label(form, text=label).grid(row=r*2, column=c, sticky="w", padx=5, pady=(2, 0))
            ttk.Entry(form, textvariable=self.client_vars[key], width=34).grid(row=r*2+1, column=c, sticky="ew", padx=5, pady=(0, 4))
        for c in range(3): form.columnconfigure(c, weight=1)
        btns = ttk.Frame(form); btns.grid(row=4, column=0, columnspan=3, sticky="w", pady=4)
        ttk.Button(btns, text="Сохранить клиента", command=self.save_client).pack(side="left", padx=3)
        ttk.Button(btns, text="Очистить форму", command=self.clear_client_form).pack(side="left", padx=3)
        ttk.Button(btns, text="Удалить выбранного", command=self.delete_client).pack(side="left", padx=3)
        ttk.Label(self.client_tab, text="Список клиентов").pack(anchor="w")
        self.clients_tree = self.make_tree(self.client_tab, ("id","name","phone","email","cars"),
            ("№","Ф.И.О.","Телефон","Почта","Автомобилей"), [55,240,150,220,100], 12)
        self.clients_tree.bind("<<TreeviewSelect>>", self.select_client)

    def build_cars_tab(self):
        form = ttk.LabelFrame(self.car_tab, text="Данные автомобиля", padding=8)
        form.pack(fill="x", pady=(0, 8))
        self.car_vars = {k: tk.StringVar() for k in ["plate","brand","model","year","color","vin","mileage","owner"]}
        specs = [("Госномер","plate"),("Марка","brand"),("Модель","model"),("Год","year"),
                 ("Цвет","color"),("VIN-код","vin"),("Пробег, км","mileage"),("Владелец","owner")]
        for i,(label,key) in enumerate(specs):
            r,c=divmod(i,4)
            ttk.Label(form,text=label).grid(row=r*2,column=c,sticky="w",padx=4)
            if key=="brand":
                w=ttk.Combobox(form,textvariable=self.car_vars[key],values=BRANDS,state="readonly",width=22)
            elif key=="owner":
                w=ttk.Combobox(form,textvariable=self.car_vars[key],state="readonly",width=22)
                self.owner_combo=w
            else:
                w=ttk.Entry(form,textvariable=self.car_vars[key],width=25)
            w.grid(row=r*2+1,column=c,sticky="ew",padx=4,pady=(0,5))
        for c in range(4): form.columnconfigure(c,weight=1)
        btns=ttk.Frame(form); btns.grid(row=4,column=0,columnspan=4,sticky="w")
        ttk.Button(btns,text="Сохранить автомобиль",command=self.save_car).pack(side="left",padx=3)
        ttk.Button(btns,text="Очистить форму",command=self.clear_car_form).pack(side="left",padx=3)
        ttk.Button(btns,text="Удалить выбранный",command=self.delete_car).pack(side="left",padx=3)
        ttk.Label(self.car_tab,text="Список автомобилей").pack(anchor="w")
        self.cars_tree=self.make_tree(self.car_tab,("plate","brand","model","year","mileage","owner"),
            ("Госномер","Марка","Модель","Год","Пробег","Владелец"),[120,130,150,80,110,220],12)
        self.cars_tree.bind("<<TreeviewSelect>>",self.select_car)

    def build_order_tab(self):
        top=ttk.LabelFrame(self.order_tab,text="Основная информация",padding=8); top.pack(fill="x")
        self.order_vars={k:tk.StringVar() for k in ["number","client","car","created","reason","master","deadline","status","discount"]}
        self.order_vars["created"].set(date.today().isoformat())
        self.order_vars["status"].set("Принят")
        fields=[("Номер заказа","number"),("Клиент","client"),("Автомобиль","car"),("Дата (ГГГГ-ММ-ДД)","created"),
                ("Причина обращения","reason"),("Мастер","master"),("Срок выполнения (ГГГГ-ММ-ДД)","deadline"),
                ("Статус","status"),("Скидка, %","discount")]
        for i,(label,key) in enumerate(fields):
            r,c=divmod(i,3)
            ttk.Label(top,text=label).grid(row=r*2,column=c,sticky="w",padx=4)
            if key=="number":
                w=ttk.Entry(top,textvariable=self.order_vars[key],state="readonly")
            elif key=="client":
                w=ttk.Combobox(top,textvariable=self.order_vars[key],state="readonly")
                self.order_client_combo=w
            elif key=="car":
                w=ttk.Combobox(top,textvariable=self.order_vars[key],state="readonly")
                self.order_car_combo=w
            elif key=="status":
                w=ttk.Combobox(top,textvariable=self.order_vars[key],values=STATUSES,state="readonly")
            else:
                w=ttk.Entry(top,textvariable=self.order_vars[key])
            w.grid(row=r*2+1,column=c,sticky="ew",padx=4,pady=(0,5))
        for c in range(3):top.columnconfigure(c,weight=1)

        mid=ttk.Frame(self.order_tab);mid.pack(fill="both",expand=True,pady=8)
        left=ttk.LabelFrame(mid,text="Услуги",padding=7);left.pack(side="left",fill="both",expand=True,padx=(0,5))
        self.sv_name=tk.StringVar(value=SERVICE_NAMES[0]);self.sv_qty=tk.StringVar(value="1");self.sv_price=tk.StringVar()
        row=ttk.Frame(left);row.pack(fill="x")
        ttk.Combobox(row,textvariable=self.sv_name,values=SERVICE_NAMES,state="readonly",width=24).pack(side="left",padx=2)
        ttk.Entry(row,textvariable=self.sv_qty,width=7).pack(side="left",padx=2)
        ttk.Entry(row,textvariable=self.sv_price,width=10).pack(side="left",padx=2)
        ttk.Button(row,text="Добавить",command=self.add_service).pack(side="left",padx=2)
        self.service_tree=self.make_tree(left,("name","quantity","price","total"),("Услуга","Количество","Цена","Стоимость"),[190,85,95,110],5)
        ttk.Button(left,text="Удалить услугу",command=self.remove_service).pack(anchor="e",pady=3)

        right=ttk.LabelFrame(mid,text="Запчасти",padding=7);right.pack(side="left",fill="both",expand=True,padx=(5,0))
        self.pt_name=tk.StringVar();self.pt_article=tk.StringVar();self.pt_qty=tk.StringVar(value="1");self.pt_price=tk.StringVar()
        row=ttk.Frame(right);row.pack(fill="x")
        for var,wid in [(self.pt_name,14),(self.pt_article,10),(self.pt_qty,5),(self.pt_price,8)]:
            ttk.Entry(row,textvariable=var,width=wid).pack(side="left",padx=2)
        ttk.Button(row,text="Добавить",command=self.add_part).pack(side="left",padx=2)
        self.part_tree=self.make_tree(right,("name","article","quantity","price","total"),("Запчасть","Артикул","Кол-во","Цена","Итого"),[145,90,65,80,90],5)
        ttk.Button(right,text="Удалить запчасть",command=self.remove_part).pack(anchor="e",pady=3)

        bottom=ttk.Frame(self.order_tab);bottom.pack(fill="x")
        self.total_label=ttk.Label(bottom,text="Услуги: 0.00 | Запчасти: 0.00 | Скидка: 0.00 | Итого: 0.00",font=("Segoe UI",11,"bold"))
        self.total_label.pack(side="left",padx=5)
        ttk.Button(bottom,text="Очистить заказ",command=self.clear_order_form).pack(side="right",padx=4)
        ttk.Button(bottom,text="Оформить заказ",command=self.create_order).pack(side="right",padx=4)

    def build_orders_tab(self):
        search=ttk.LabelFrame(self.orders_tab,text="Поиск и фильтры",padding=7);search.pack(fill="x",pady=(0,7))
        ttk.Label(search,text="Поиск (номер, клиент, телефон, госномер, VIN)").grid(row=0,column=0,sticky="w")
        ttk.Entry(search,textvariable=self.search_var,width=42).grid(row=1,column=0,padx=3,sticky="ew")
        ttk.Label(search,text="Статус").grid(row=0,column=1)
        ttk.Combobox(search,textvariable=self.status_filter,values=["Все"]+STATUSES,state="readonly",width=18).grid(row=1,column=1,padx=3)
        ttk.Label(search,text="Мастер").grid(row=0,column=2)
        self.master_combo=ttk.Combobox(search,textvariable=self.master_filter,state="readonly",width=16)
        self.master_combo.grid(row=1,column=2,padx=3)
        ttk.Label(search,text="Марка").grid(row=0,column=3)
        ttk.Combobox(search,textvariable=self.brand_filter,values=["Все"]+BRANDS,state="readonly",width=15).grid(row=1,column=3,padx=3)
        ttk.Label(search,text="Стоимость от / до").grid(row=0,column=4)
        costbox=ttk.Frame(search);costbox.grid(row=1,column=4)
        ttk.Entry(costbox,textvariable=self.min_cost_var,width=9).pack(side="left")
        ttk.Entry(costbox,textvariable=self.max_cost_var,width=9).pack(side="left")
        ttk.Label(search,text="Дата от / до (ГГГГ-ММ-ДД)").grid(row=0,column=5)
        datebox=ttk.Frame(search);datebox.grid(row=1,column=5)
        ttk.Entry(datebox,textvariable=self.from_date_var,width=12).pack(side="left")
        ttk.Entry(datebox,textvariable=self.to_date_var,width=12).pack(side="left")
        ttk.Button(search,text="Найти",command=self.refresh_orders).grid(row=1,column=6,padx=3)
        ttk.Button(search,text="Сбросить",command=self.reset_filters).grid(row=1,column=7,padx=3)
        ttk.Label(search,text="Сортировка").grid(row=0,column=8)
        ttk.Combobox(search,textvariable=self.sort_var,values=["Дата","Номер","Срок","Стоимость","Статус"],state="readonly",width=12).grid(row=1,column=8)
        for c in range(9):search.columnconfigure(c,weight=1)
        self.search_var.trace_add("write",lambda *_:self.refresh_orders())
        cols=("number","created","client","car","master","total","deadline","status")
        self.orders_tree=self.make_tree(self.orders_tab,cols,("Номер","Дата","Клиент","Автомобиль","Мастер","Стоимость","Срок","Статус"),
                                        [105,100,180,160,120,100,105,145],15)
        self.orders_tree.tag_configure("overdue",foreground="red")
        self.orders_tree.bind("<Double-1>",lambda e:self.view_order())
        buttons=ttk.Frame(self.orders_tab);buttons.pack(fill="x",pady=5)
        ttk.Button(buttons,text="Просмотреть заказ",command=self.view_order).pack(side="left",padx=3)
        ttk.Button(buttons,text="Изменить статус",command=self.change_status).pack(side="left",padx=3)
        ttk.Button(buttons,text="Удалить заказ",command=self.delete_order).pack(side="left",padx=3)
        ttk.Button(buttons,text="Обновить список",command=self.refresh_orders).pack(side="left",padx=3)

    def build_stats_tab(self):
        self.stats_text=tk.Text(self.stats_tab,wrap="word",font=("Consolas",11),height=20)
        self.stats_text.pack(fill="both",expand=True)
        ttk.Button(self.stats_tab,text="Обновить статистику",command=self.refresh_stats).pack(anchor="e",pady=5)

    def client_by_id(self, cid):
        return next((x for x in self.clients if x["id"]==str(cid)),None)
    def car_by_plate(self, plate):
        return next((x for x in self.cars if x["plate"]==plate),None)
    def client_name(self,cid):
        c=self.client_by_id(cid);return c["name"] if c else "Неизвестный клиент"
    def money(self,value):
        return f"{float(value):,.2f}".replace(",", " ")

    def refresh_all(self):
        self.refresh_clients();self.refresh_cars();self.refresh_combos();self.refresh_orders();self.refresh_stats()
    def refresh_clients(self):
        self.clients_tree.delete(*self.clients_tree.get_children())
        for c in self.clients:
            count=sum(1 for car in self.cars if car["owner_id"]==c["id"])
            self.clients_tree.insert("","end",values=(c["id"],c["name"],c["phone"],c["email"],count))
    def refresh_cars(self):
        self.cars_tree.delete(*self.cars_tree.get_children())
        for c in self.cars:
            self.cars_tree.insert("","end",values=(c["plate"],c["brand"],c["model"],c["year"],c["mileage"],self.client_name(c["owner_id"])))
    def refresh_combos(self):
        owners=[f'{c["id"]} — {c["name"]}' for c in self.clients]
        self.owner_combo["values"]=owners
        self.order_client_combo["values"]=owners
        cars=[f'{c["plate"]} — {c["brand"]} {c["model"]}' for c in self.cars]
        self.order_car_combo["values"]=cars
        masters=sorted({o["master"] for o in self.orders if o.get("master")})
        self.master_combo["values"]=["Все"]+masters
        if self.master_filter.get() not in self.master_combo["values"]:self.master_filter.set("Все")

    def clear_client_form(self):
        self.edit_client_id=None
        for v in self.client_vars.values():v.set("")
    def save_client(self):
        name=self.client_vars["name"].get().strip();phone=self.client_vars["phone"].get().strip()
        email=self.client_vars["email"].get().strip()
        if not name or not phone or not email:
            messagebox.showwarning("Проверка","Заполните Ф.И.О., телефон и электронную почту.");return
        if len(phone)<7 or not any(ch.isdigit() for ch in phone):
            messagebox.showwarning("Телефон","Введите корректный номер телефона.");return
        if "@" not in email or "." not in email.split("@")[-1]:
            messagebox.showwarning("Почта","Введите корректный адрес электронной почты.");return
        if any(c["phone"]==phone and c["id"]!=str(self.edit_client_id) for c in self.clients):
            messagebox.showwarning("Дубликат","Клиент с таким номером телефона уже существует.");return
        if self.edit_client_id:
            c=self.client_by_id(self.edit_client_id)
            c.update({k:v.get().strip() for k,v in self.client_vars.items()})
        else:
            cid=str(max([int(c["id"]) for c in self.clients] or [0])+1)
            self.clients.append({"id":cid,**{k:v.get().strip() for k,v in self.client_vars.items()}})
        self.save_all();self.clear_client_form();self.refresh_all()
    def select_client(self,event=None):
        sel=self.clients_tree.selection()
        if not sel:return
        vals=self.clients_tree.item(sel[0],"values");c=self.client_by_id(vals[0])
        if c:
            self.edit_client_id=c["id"]
            for k in self.client_vars:self.client_vars[k].set(c.get(k,""))
    def delete_client(self):
        sel=self.clients_tree.selection()
        if not sel:messagebox.showinfo("Удаление","Выберите клиента.");return
        cid=str(self.clients_tree.item(sel[0],"values")[0])
        if any(o["client_id"]==cid and o["status"] not in ("Выдан клиенту","Отменён") for o in self.orders):
            messagebox.showwarning("Запрет","Нельзя удалить клиента с активными заказами.");return
        if messagebox.askyesno("Подтверждение","Удалить выбранного клиента?"):
            self.clients=[c for c in self.clients if c["id"]!=cid]
            self.save_all();self.clear_client_form();self.refresh_all()

    def clear_car_form(self):
        self.edit_car_plate=None
        for v in self.car_vars.values():v.set("")
    def save_car(self):
        d={k:v.get().strip() for k,v in self.car_vars.items()}
        try:year=int(d["year"]);mileage=int(d["mileage"])
        except ValueError:messagebox.showwarning("Проверка","Год и пробег должны быть целыми числами.");return
        if not d["plate"] or not d["brand"] or not d["model"] or not d["vin"] or not d["owner"]:
            messagebox.showwarning("Проверка","Заполните госномер, марку, модель, VIN и владельца.");return
        if year<1950 or year>date.today().year+1 or mileage<0:
            messagebox.showwarning("Проверка","Проверьте год выпуска и пробег.");return
        if any(c["plate"].lower()==d["plate"].lower() and c["plate"]!=self.edit_car_plate for c in self.cars):
            messagebox.showwarning("Дубликат","Автомобиль с таким госномером уже существует.");return
        if any(c["vin"].lower()==d["vin"].lower() and c["plate"]!=self.edit_car_plate for c in self.cars):
            messagebox.showwarning("Дубликат","Автомобиль с таким VIN уже существует.");return
        owner_id=d["owner"].split(" — ",1)[0]
        if not self.client_by_id(owner_id):messagebox.showwarning("Владелец","Выберите существующего клиента.");return
        car={"plate":d["plate"].upper(),"brand":d["brand"],"model":d["model"],"year":str(year),
             "color":d["color"],"vin":d["vin"].upper(),"mileage":str(mileage),"owner_id":owner_id}
        if self.edit_car_plate:
            old=self.car_by_plate(self.edit_car_plate);old.update(car)
            for o in self.orders:
                if o["car_plate"]==self.edit_car_plate:o["car_plate"]=car["plate"]
        else:self.cars.append(car)
        self.save_all();self.clear_car_form();self.refresh_all()
    def select_car(self,event=None):
        sel=self.cars_tree.selection()
        if not sel:return
        plate=self.cars_tree.item(sel[0],"values")[0];c=self.car_by_plate(plate)
        if c:
            self.edit_car_plate=plate
            for k in ["plate","brand","model","year","color","vin","mileage"]:self.car_vars[k].set(c.get(k,""))
            owner=self.client_by_id(c["owner_id"])
            self.car_vars["owner"].set(f'{owner["id"]} — {owner["name"]}' if owner else "")
    def delete_car(self):
        sel=self.cars_tree.selection()
        if not sel:messagebox.showinfo("Удаление","Выберите автомобиль.");return
        plate=self.cars_tree.item(sel[0],"values")[0]
        if any(o["car_plate"]==plate and o["status"] not in ("Выдан клиенту","Отменён") for o in self.orders):
            messagebox.showwarning("Запрет","Нельзя удалить автомобиль с активным заказом.");return
        if messagebox.askyesno("Подтверждение","Удалить выбранный автомобиль?"):
            self.cars=[c for c in self.cars if c["plate"]!=plate]
            self.save_all();self.clear_car_form();self.refresh_all()

    def update_order_number(self):
        nums=[]
        for o in self.orders:
            try:nums.append(int(o["number"].split("-")[1]))
            except:pass
        self.order_vars["number"].set(f"ORD-{max(nums or [0])+1:04d}")
    def add_service(self):
        try:q=int(self.sv_qty.get());p=float(self.sv_price.get())
        except ValueError:messagebox.showwarning("Услуга","Количество должно быть целым, цена — числом.");return
        if q<=0 or p<0:messagebox.showwarning("Услуга","Количество должно быть больше нуля, цена не может быть отрицательной.");return
        self.order_service_rows.append({"name":self.sv_name.get(),"quantity":q,"price":p,"total":q*p})
        self.refresh_order_lines()
    def remove_service(self):
        sel=self.service_tree.selection()
        if sel:self.order_service_rows.pop(int(self.service_tree.item(sel[0],"tags")[0]));self.refresh_order_lines()
    def add_part(self):
        name=self.pt_name.get().strip();article=self.pt_article.get().strip()
        try:q=int(self.pt_qty.get());p=float(self.pt_price.get())
        except ValueError:messagebox.showwarning("Запчасть","Количество должно быть целым, цена — числом.");return
        if not name or q<=0 or p<0:messagebox.showwarning("Запчасть","Укажите название, положительное количество и неотрицательную цену.");return
        self.order_part_rows.append({"name":name,"article":article,"quantity":q,"price":p,"total":q*p})
        self.pt_name.set("");self.pt_article.set("");self.pt_qty.set("1");self.pt_price.set("")
        self.refresh_order_lines()
    def remove_part(self):
        sel=self.part_tree.selection()
        if sel:self.order_part_rows.pop(int(self.part_tree.item(sel[0],"tags")[0]));self.refresh_order_lines()
    def refresh_order_lines(self):
        self.service_tree.delete(*self.service_tree.get_children())
        for i,x in enumerate(self.order_service_rows):self.service_tree.insert("","end",values=(x["name"],x["quantity"],self.money(x["price"]),self.money(x["total"])),tags=(str(i),))
        self.part_tree.delete(*self.part_tree.get_children())
        for i,x in enumerate(self.order_part_rows):self.part_tree.insert("","end",values=(x["name"],x["article"],x["quantity"],self.money(x["price"]),self.money(x["total"])),tags=(str(i),))
        self.update_total()
    def calculate_total(self):
        services=sum(x["total"] for x in self.order_service_rows)
        parts=sum(x["total"] for x in self.order_part_rows)
        try:discount=float(self.order_vars["discount"].get() or 0)
        except ValueError:discount=0
        subtotal=services+parts
        return services,parts,subtotal*discount/100,subtotal*(1-discount/100)
    def update_total(self):
        s,p,d,t=self.calculate_total()
        self.total_label.config(text=f"Услуги: {self.money(s)} | Запчасти: {self.money(p)} | Скидка: {self.money(d)} | Итого: {self.money(t)}")
    def clear_order_form(self):
        for k,v in self.order_vars.items():
            if k=="created":v.set(date.today().isoformat())
            elif k=="status":v.set("Принят")
            elif k=="discount":v.set("0")
            elif k=="number":pass
            else:v.set("")
        self.order_service_rows=[];self.order_part_rows=[];self.refresh_order_lines();self.update_order_number()
    def create_order(self):
        client=self.order_vars["client"].get();car=self.order_vars["car"].get()
        reason=self.order_vars["reason"].get().strip();master=self.order_vars["master"].get().strip()
        created=self.order_vars["created"].get().strip();deadline=self.order_vars["deadline"].get().strip()
        if not client or not car or not reason or not master or not self.order_service_rows:
            messagebox.showwarning("Проверка заказа","Выберите клиента и автомобиль, укажите причину и мастера, добавьте хотя бы одну услугу.");return
        try:
            datetime.strptime(created,"%Y-%m-%d");datetime.strptime(deadline,"%Y-%m-%d")
            discount=float(self.order_vars["discount"].get() or 0)
            if not 0<=discount<=100:raise ValueError
        except ValueError:
            messagebox.showwarning("Проверка заказа","Проверьте даты и скидку (от 0 до 100%).");return
        client_id=client.split(" — ",1)[0];plate=car.split(" — ",1)[0]
        if not self.client_by_id(client_id) or not self.car_by_plate(plate):
            messagebox.showwarning("Проверка заказа","Выберите существующего клиента и автомобиль.");return
        if self.car_by_plate(plate)["owner_id"]!=client_id:
            messagebox.showwarning("Проверка заказа","Выбранный автомобиль не принадлежит выбранному клиенту.");return
        s,p,d,total=self.calculate_total()
        number=self.order_vars["number"].get()
        history=[{"time":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),"status":"Принят"}]
        order={"number":number,"client_id":client_id,"car_plate":plate,"created":created,"reason":reason,
               "master":master,"deadline":deadline,"status":"Принят","discount":str(discount),
               "total":str(round(total,2)),"services_json":json.dumps(self.order_service_rows,ensure_ascii=False),
               "parts_json":json.dumps(self.order_part_rows,ensure_ascii=False),
               "history_json":json.dumps(history,ensure_ascii=False),"finished_at":""}
        self.orders.append(order)
        for x in self.order_service_rows:self.services.append({"order_id":number,**{k:str(v) for k,v in x.items()}})
        for x in self.order_part_rows:self.parts.append({"order_id":number,**{k:str(v) for k,v in x.items()}})
        self.save_all();messagebox.showinfo("Заказ оформлен",f"Заказ {number} успешно создан.\nИтоговая стоимость: {self.money(total)}")
        self.clear_order_form();self.refresh_all();self.tabs.select(self.orders_tab)

    def reset_filters(self):
        self.search_var.set("");self.status_filter.set("Все");self.master_filter.set("Все");self.brand_filter.set("Все")
        for v in [self.min_cost_var,self.max_cost_var,self.from_date_var,self.to_date_var]:v.set("")
        self.refresh_orders()
    def refresh_orders(self):
        if not hasattr(self,"orders_tree"):return
        query=self.search_var.get().strip().lower()
        result=[]
        for o in self.orders:
            c=self.client_by_id(o["client_id"]);car=self.car_by_plate(o["car_plate"])
            searchable=" ".join([o["number"],self.client_name(o["client_id"]),c["phone"] if c else "",
                                 o["car_plate"],car["vin"] if car else "",o["master"],o["reason"]]).lower()
            if query and query not in searchable:continue
            if self.status_filter.get()!="Все" and o["status"]!=self.status_filter.get():continue
            if self.master_filter.get()!="Все" and o["master"]!=self.master_filter.get():continue
            if self.brand_filter.get()!="Все" and (not car or car["brand"]!=self.brand_filter.get()):continue
            try:
                cost=float(o["total"])
                if self.min_cost_var.get().strip() and cost<float(self.min_cost_var.get()):continue
                if self.max_cost_var.get().strip() and cost>float(self.max_cost_var.get()):continue
            except ValueError:pass
            if self.from_date_var.get().strip() and o["created"]<self.from_date_var.get().strip():continue
            if self.to_date_var.get().strip() and o["created"]>self.to_date_var.get().strip():continue
            result.append(o)
        key=self.sort_var.get()
        if key=="Номер":result.sort(key=lambda x:x["number"])
        elif key=="Срок":result.sort(key=lambda x:x["deadline"])
        elif key=="Стоимость":result.sort(key=lambda x:float(x.get("total",0)),reverse=True)
        elif key=="Статус":result.sort(key=lambda x:x["status"])
        else:result.sort(key=lambda x:x["created"],reverse=True)
        self.orders_tree.delete(*self.orders_tree.get_children())
        today=date.today().isoformat()
        for o in result:
            car=self.car_by_plate(o["car_plate"])
            overdue=o["deadline"]<today and o["status"] not in ("Выдан клиенту","Отменён")
            vals=(o["number"],o["created"],self.client_name(o["client_id"]),
                  f'{o["car_plate"]} ({car["brand"]} {car["model"]})' if car else o["car_plate"],
                  o["master"],self.money(o["total"]),o["deadline"],o["status"])
            self.orders_tree.insert("","end",values=vals,tags=("overdue",) if overdue else ())
    def selected_order(self):
        sel=self.orders_tree.selection()
        if not sel:messagebox.showinfo("Заказ","Выберите заказ из списка.");return None
        number=self.orders_tree.item(sel[0],"values")[0]
        return next((o for o in self.orders if o["number"]==number),None)
    def change_status(self):
        o=self.selected_order()
        if not o:return
        if o["status"]=="Выдан клиенту":
            messagebox.showwarning("Запрет","Выданный клиенту заказ нельзя изменять.");return
        win=tk.Toplevel(self.root);win.title(f'Статус заказа {o["number"]}');win.geometry("360x150");win.transient(self.root);win.grab_set()
        ttk.Label(win,text="Новый статус:").pack(pady=(15,5))
        var=tk.StringVar(value=o["status"])
        ttk.Combobox(win,textvariable=var,values=STATUSES,state="readonly",width=28).pack()
        def apply():
            new=var.get()
            if new!=o["status"]:
                o["status"]=new
                try:hist=json.loads(o.get("history_json") or "[]")
                except:hist=[]
                hist.append({"time":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),"status":new})
                o["history_json"]=json.dumps(hist,ensure_ascii=False)
                if new=="Выдан клиенту":o["finished_at"]=datetime.now().strftime("%Y-%m-%d")
                self.save_all();self.refresh_all()
            win.destroy()
        ttk.Button(win,text="Сохранить статус",command=apply).pack(pady=12)
    def view_order(self):
        o=self.selected_order()
        if not o:return
        c=self.client_by_id(o["client_id"]);car=self.car_by_plate(o["car_plate"])
        win=tk.Toplevel(self.root);win.title(f'Заказ {o["number"]}');win.geometry("760x650")
        text=tk.Text(win,wrap="word",font=("Segoe UI",10));text.pack(fill="both",expand=True,padx=10,pady=10)
        text.insert("end",f'ЗАКАЗ {o["number"]}\n'+"="*65+"\n")
        text.insert("end",f'Дата: {o["created"]}\nКлиент: {c["name"] if c else "—"}\nТелефон: {c["phone"] if c else "—"}\n')
        text.insert("end",f'Автомобиль: {o["car_plate"]} — {car["brand"]} {car["model"]} ({car["year"]}), VIN: {car["vin"]}\n' if car else f'Автомобиль: {o["car_plate"]}\n')
        text.insert("end",f'Причина: {o["reason"]}\nМастер: {o["master"]}\nСрок: {o["deadline"]}\nСтатус: {o["status"]}\n\nУСЛУГИ:\n')
        try:services=json.loads(o.get("services_json") or "[]")
        except:services=[]
        for x in services:text.insert("end",f'• {x["name"]}: {x["quantity"]} × {self.money(x["price"])} = {self.money(x["total"])}\n')
        text.insert("end","\nЗАПЧАСТИ:\n")
        try:parts=json.loads(o.get("parts_json") or "[]")
        except:parts=[]
        for x in parts:text.insert("end",f'• {x["name"]} ({x.get("article","")}): {x["quantity"]} × {self.money(x["price"])} = {self.money(x["total"])}\n')
        subtotal=sum(float(x["total"]) for x in services+parts)
        text.insert("end",f'\nСумма до скидки: {self.money(subtotal)}\nСкидка: {o["discount"]}%\nИТОГО: {self.money(o["total"])}\n\nИСТОРИЯ СТАТУСОВ:\n')
        try:history=json.loads(o.get("history_json") or "[]")
        except:history=[]
        for h in history:text.insert("end",f'• {h["time"]} — {h["status"]}\n')
        text.config(state="disabled")
    def delete_order(self):
        o=self.selected_order()
        if not o:return
        if o["status"]=="Выдан клиенту":
            messagebox.showwarning("Запрет","Нельзя удалить выданный заказ.");return
        if messagebox.askyesno("Подтверждение",f'Удалить заказ {o["number"]}?'):
            self.orders=[x for x in self.orders if x["number"]!=o["number"]]
            self.services=[x for x in self.services if x["order_id"]!=o["number"]]
            self.parts=[x for x in self.parts if x["order_id"]!=o["number"]]
            self.save_all();self.refresh_all()

    def refresh_stats(self):
        if not hasattr(self,"stats_text"):return
        total=len(self.orders)
        active=sum(o["status"] not in ("Выдан клиенту","Отменён") for o in self.orders)
        done=sum(o["status"]=="Выдан клиенту" for o in self.orders)
        cancelled=sum(o["status"]=="Отменён" for o in self.orders)
        costs=[float(o.get("total",0)) for o in self.orders if o["status"]!="Отменён"]
        revenue=sum(costs);average=revenue/len(costs) if costs else 0
        lines=["ОБЩАЯ СТАТИСТИКА АВТОСЕРВИСА","="*55,
               f"Всего заказов: {total}",f"Активные заказы: {active}",
               f"Завершённые (выданы): {done}",f"Отменённые: {cancelled}",
               f"Общая стоимость заказов: {self.money(revenue)}",
               f"Средняя стоимость заказа: {self.money(average)}","",
               "ОТЧЁТ ПО МАСТЕРАМ","="*55,"Мастер | Заказов | Стоимость работ | Средняя длительность"]
        masters=sorted({o["master"] for o in self.orders})
        for master in masters:
            items=[o for o in self.orders if o["master"]==master and o["status"]!="Отменён"]
            amount=sum(float(o["total"]) for o in items)
            durations=[]
            for o in items:
                end=o.get("finished_at")
                if end:
                    try:durations.append((datetime.strptime(end,"%Y-%m-%d").date()-datetime.strptime(o["created"],"%Y-%m-%d").date()).days)
                    except:pass
            avg=sum(durations)/len(durations) if durations else 0
            lines.append(f"{master} | {len(items)} | {self.money(amount)} | {avg:.1f} дн.")
        lines += ["","ПРОСРОЧЕННЫЕ ЗАКАЗЫ","="*55]
        late=[o for o in self.orders if o["deadline"]<date.today().isoformat() and o["status"] not in ("Выдан клиенту","Отменён")]
        if late:
            lines += [f'{o["number"]} — срок {o["deadline"]}, мастер: {o["master"]}' for o in late]
        else:lines.append("Просроченных заказов нет.")
        self.stats_text.config(state="normal");self.stats_text.delete("1.0","end");self.stats_text.insert("end","\n".join(lines));self.stats_text.config(state="disabled")
        if late and hasattr(self,"_warned_late") is False:
            self._warned_late=True
            messagebox.showwarning("Просроченные заказы",f"Обнаружено просроченных заказов: {len(late)}. Они выделены красным.")
    def backup(self):
        stamp=datetime.now().strftime("%Y%m%d_%H%M%S")
        dest=APP_DIR/f"резервная_копия_{stamp}"
        try:
            dest.mkdir()
            for p in FILES.values():
                if p.exists():shutil.copy2(p,dest/p.name)
            messagebox.showinfo("Резервная копия",f"Копия создана:\n{dest}")
        except OSError as exc:messagebox.showerror("Ошибка",f"Не удалось создать копию:\n{exc}")

if __name__=="__main__":
    root=tk.Tk()
    app=AutoServiceApp(root)
    root.mainloop()
