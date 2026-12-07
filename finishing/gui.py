# -*- coding: utf-8 -*-
"""Графический интерфейс ЛР2 на Tkinter."""
import math
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from finishing import (DEFAULT_RESERVE, LAMINATE_PACKS, TILE_SIZES,
                       WALLPAPER_SIZES, CalculationsDB, Laminate, Tile,
                       Wallpaper, export_docx, export_xlsx)

MATERIALS = {
    'Обои': WALLPAPER_SIZES,
    'Плитка': TILE_SIZES,
    'Ламинат': LAMINATE_PACKS,
}

PRICE_LABELS = {
    'Обои': 'Цена за рулон, руб.',
    'Плитка': 'Цена за плитку, руб.',
    'Ламинат': 'Цена за упаковку, руб.',
}


def parse_number(text, title, positive=True):
    """Разбираю число из поля ввода и проверяю его."""
    try:
        value = float(str(text).replace(',', '.').strip())
    except ValueError:
        raise ValueError(f'{title}: нужно число') from None
    if not math.isfinite(value):
        raise ValueError(f'{title}: число должно быть конечным')
    if positive and value <= 0:
        raise ValueError(f'{title}: число должно быть положительным')
    if not positive and value < 0:
        raise ValueError(f'{title}: число не может быть отрицательным')
    return value


class MaterialWindow(tk.Tk):
    """Окно расчёта закупки отделочных материалов."""

    def __init__(self, db=None):
        """Создаю окно и подключаю базу расчётов."""
        super().__init__()
        self.db = db if db is not None else CalculationsDB()
        self.title('Отделочные материалы — расчёт закупки')
        self.geometry('980x640')
        self.minsize(840, 560)
        self._build_style()
        self._build_ui()
        self.refresh()
        self.protocol('WM_DELETE_WINDOW', self.on_close)

    def _build_style(self):
        """Настраиваю тему и шрифты."""
        style = ttk.Style(self)
        style.theme_use('clam')
        style.configure('Title.TLabel', font=('Segoe UI Semibold', 16))
        style.configure('Hint.TLabel', foreground='#5f6368')
        style.configure('Result.TLabel', font=('Segoe UI Semibold', 11),
                        foreground='#174ea6')
        style.configure('Treeview', rowheight=26, font=('Segoe UI', 9))
        style.configure('Treeview.Heading', font=('Segoe UI Semibold', 9))

    def _build_ui(self):
        """Собираю форму, результат и таблицу."""
        self.columnconfigure(0, weight=0)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)

        header = ttk.Frame(self, padding=(16, 14, 16, 8))
        header.grid(row=0, column=0, columnspan=2, sticky='ew')
        ttk.Label(header, text='Отделочные материалы',
                  style='Title.TLabel').pack(anchor='w')
        ttk.Label(
            header,
            text='Расчёт количества и стоимости закупки по площади',
            style='Hint.TLabel',
        ).pack(anchor='w', pady=(2, 0))

        form = ttk.LabelFrame(self, text=' Новый расчёт ', padding=12)
        form.grid(row=1, column=0, sticky='nsw', padx=(16, 8), pady=8)
        form.columnconfigure(1, weight=1)

        self.material_var = tk.StringVar(value='Обои')
        self.size_var = tk.StringVar()
        self.area_var = tk.StringVar()
        self.price_var = tk.StringVar()
        self.reserve_var = tk.StringVar(value=str(DEFAULT_RESERVE))

        ttk.Label(form, text='Материал').grid(row=0, column=0, sticky='w', pady=4)
        material_box = ttk.Combobox(
            form, textvariable=self.material_var, values=tuple(MATERIALS),
            state='readonly', width=24,
        )
        material_box.grid(row=0, column=1, sticky='ew', pady=4)
        material_box.bind('<<ComboboxSelected>>', lambda _event: self._update_sizes())

        ttk.Label(form, text='Размер').grid(row=1, column=0, sticky='w', pady=4)
        self.size_box = ttk.Combobox(
            form, textvariable=self.size_var, state='readonly', width=24,
        )
        self.size_box.grid(row=1, column=1, sticky='ew', pady=4)

        ttk.Label(form, text='Площадь поверхности, м²').grid(
            row=2, column=0, sticky='w', pady=4)
        ttk.Entry(form, textvariable=self.area_var, width=24).grid(
            row=2, column=1, sticky='ew', pady=4)

        self.price_label = ttk.Label(form, text=PRICE_LABELS['Обои'])
        self.price_label.grid(row=3, column=0, columnspan=2, sticky='w', pady=(8, 0))
        ttk.Entry(form, textvariable=self.price_var, width=24).grid(
            row=4, column=1, sticky='ew', pady=4)

        ttk.Label(form, text='Запас на подрезку, %').grid(
            row=5, column=0, sticky='w', pady=4)
        ttk.Entry(form, textvariable=self.reserve_var, width=24).grid(
            row=5, column=1, sticky='ew', pady=4)

        ttk.Button(form, text='Рассчитать и сохранить',
                   command=self.on_calculate).grid(
            row=6, column=0, columnspan=2, sticky='ew', pady=(14, 6))

        self.result_var = tk.StringVar(
            value='Введите параметры и нажмите «Рассчитать».')
        ttk.Label(
            form, textvariable=self.result_var, style='Result.TLabel',
            wraplength=310, justify='left',
        ).grid(row=7, column=0, columnspan=2, sticky='w', pady=(10, 0))

        ttk.Label(
            form, text='Расчёт автоматически сохраняется в calculations.db',
            style='Hint.TLabel', wraplength=310, justify='left',
        ).grid(row=8, column=0, columnspan=2, sticky='w', pady=(8, 0))

        table_card = ttk.LabelFrame(self, text=' Сохранённые расчёты ', padding=8)
        table_card.grid(row=1, column=1, sticky='nsew', padx=(8, 16), pady=8)
        table_card.rowconfigure(0, weight=1)
        table_card.columnconfigure(0, weight=1)

        columns = ('id', 'material', 'area', 'params', 'units', 'cost', 'created')
        self.tree = ttk.Treeview(
            table_card, columns=columns, show='headings', selectmode='browse')
        headings = {
            'id': ('№', 46),
            'material': ('Материал', 90),
            'area': ('Площадь', 80),
            'params': ('Параметры', 150),
            'units': ('К закупке', 90),
            'cost': ('Стоимость', 100),
            'created': ('Дата', 140),
        }
        for name, (title, width) in headings.items():
            self.tree.heading(name, text=title)
            self.tree.column(name, width=width, anchor='center' if name != 'params' else 'w')
        self.tree.tag_configure('odd', background='#f7f9fc')
        self.tree.tag_configure('even', background='#ffffff')
        self.tree.grid(row=0, column=0, sticky='nsew')

        scroll = ttk.Scrollbar(table_card, orient='vertical',
                               command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.grid(row=0, column=1, sticky='ns')

        actions = ttk.Frame(table_card)
        actions.grid(row=1, column=0, columnspan=2, sticky='ew', pady=(8, 0))
        ttk.Button(actions, text='Экспорт в docx',
                   command=lambda: self.on_export('docx')).pack(side='left')
        ttk.Button(actions, text='Экспорт в xlsx',
                   command=lambda: self.on_export('xlsx')).pack(side='left', padx=(8, 0))
        ttk.Button(actions, text='Очистить историю',
                   command=self.on_clear).pack(side='left', padx=(8, 0))
        self.count_var = tk.StringVar(value='Записей: 0')
        ttk.Label(actions, textvariable=self.count_var,
                  style='Hint.TLabel').pack(side='right')

        self.status_var = tk.StringVar(value='Готово')
        ttk.Label(self, textvariable=self.status_var,
                  style='Hint.TLabel').grid(
            row=2, column=0, columnspan=2, sticky='w', padx=16, pady=(0, 10))

        self._update_sizes()

    def _update_sizes(self):
        """Обновляю список размеров под выбранный материал."""
        material = self.material_var.get()
        sizes = tuple(MATERIALS[material])
        self.size_box.configure(values=sizes)
        self.size_var.set(sizes[0])
        self.price_label.configure(text=PRICE_LABELS[material])

    def _build_material(self):
        """Создаю материал из полей формы."""
        material = self.material_var.get()
        size_name = self.size_var.get()
        area = parse_number(self.area_var.get(), 'Площадь')
        price = parse_number(self.price_var.get(), 'Цена')
        reserve = parse_number(self.reserve_var.get(), 'Запас', positive=False)

        if material == 'Обои':
            width, length = WALLPAPER_SIZES[size_name]
            return Wallpaper(area, width, length, price, reserve)
        if material == 'Плитка':
            side_a, side_b = TILE_SIZES[size_name]
            return Tile(area, side_a, side_b, price, reserve)
        return Laminate(area, LAMINATE_PACKS[size_name], price, reserve)

    def on_calculate(self):
        """Считаю материал, сохраняю расчёт и обновляю таблицу."""
        try:
            material = self._build_material()
        except ValueError as error:
            messagebox.showerror('Ошибка', str(error))
            return
        self.db.add(material)
        self.result_var.set(str(material))
        self.status_var.set('Расчёт сохранён в calculations.db')
        self.refresh()

    def refresh(self):
        """Перечитываю расчёты из базы и заполняю таблицу."""
        for item in self.tree.get_children():
            self.tree.delete(item)
        rows = self.db.all()
        for index, row in enumerate(rows):
            id_, material, area, params, units, cost, created = row
            self.tree.insert(
                '', 'end',
                values=(id_, material, f'{area:g}', params, units,
                        f'{cost:.2f}', created),
                tags=('odd' if index % 2 else 'even',),
            )
        self.count_var.set(f'Записей: {len(rows)}')

    def on_export(self, kind):
        """Сохраняю отчёт в docx или xlsx."""
        rows = self.db.all()
        if not rows:
            messagebox.showinfo('Экспорт', 'Сохранённых расчётов пока нет.')
            return
        if kind == 'docx':
            path = filedialog.asksaveasfilename(
                title='Экспорт в Word', defaultextension='.docx',
                initialfile='report.docx', filetypes=[('Word', '*.docx')])
        else:
            path = filedialog.asksaveasfilename(
                title='Экспорт в Excel', defaultextension='.xlsx',
                initialfile='report.xlsx', filetypes=[('Excel', '*.xlsx')])
        if not path:
            return
        try:
            if kind == 'docx':
                export_docx(rows, path)
            else:
                export_xlsx(rows, path)
        except Exception as error:  # noqa: BLE001 - показываем текст пользователю
            messagebox.showerror('Ошибка экспорта', str(error))
            return
        messagebox.showinfo('Экспорт', f'Файл сохранён:\n{path}')
        self.status_var.set(f'Экспорт выполнен: {path}')

    def on_clear(self):
        """Очищаю историю расчётов после подтверждения."""
        if not self.db.all():
            messagebox.showinfo('История', 'История уже пуста.')
            return
        if not messagebox.askyesno('Очистка', 'Удалить все сохранённые расчёты?'):
            return
        self.db.clear()
        self.result_var.set('История очищена.')
        self.status_var.set('История расчётов очищена')
        self.refresh()

    def on_close(self):
        """Закрываю базу и окно."""
        self.db.close()
        self.destroy()


def run_gui():
    """Запускаю графический интерфейс."""
    window = MaterialWindow()
    window.mainloop()
