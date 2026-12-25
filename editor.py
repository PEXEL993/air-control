from PySide6.QtWidgets import *
from PySide6.QtCore import Qt
from engine import *
import pyautogui
from pathlib import Path

def button(text,fn,style=''):
    b=QPushButton(text)
    b.setObjectName(style)
    b.clicked.connect(fn)
    b.setCursor(Qt.PointingHandCursor)
    return b

def combo(items):
    b=QComboBox()
    b.addItems(list(items))
    return b

class Editor(QDialog):
    def __init__(self,parent):
        super().__init__(parent)
        self.setWindowTitle('AIR CONTROL    /    Жесты')
        self.resize(790,480)
        self.rules=parent.cfg['rules'].copy()
        layout=QGridLayout(self)
        layout.setContentsMargins(22,22,22,22)
        layout.setSpacing(12)
        self.table=QListWidget()
        self.table.setMinimumWidth(310)
        layout.addWidget(self.table,0,0,10,1)
        self.keys=[f'{i:04b}' for i in range(1,16)]+['pinch']
        self.pose=combo([k+'   '+label(k) if k!='pinch' and k!=label(k) else label(k) for k in self.keys])
        self.direction=combo(DIR.values())
        self.action=combo(ACTIONS.values())
        self.arg=QLineEdit()
        self.macros=combo(parent.cfg.get('macros',{}).keys())
        self.browse=button('Выбрать EXE…',self.pick)
        for i,v in enumerate([QLabel('Пальцы от указательного до мизинца\n1 — выпрямлен     0 — согнут'),self.pose,self.direction,
                QLabel('Команда'),self.action,self.arg,self.browse,button('Добавить / заменить',self.add,'primary'),
                button('Удалить выбранное',self.delete),button('Стандартные жесты',self.reset)]):
            layout.addWidget(v,i,1)
        layout.addWidget(self.macros,10,1)
        layout.addWidget(button('Отмена',self.reject),11,0)
        layout.addWidget(button('Сохранить список',self.accept,'primary'),11,1)
        self.table.currentRowChanged.connect(self.select)
        self.action.currentIndexChanged.connect(self.changed)
        self.pose.currentIndexChanged.connect(self.changed)
        self.refresh()
        self.changed()
    def changed(self):
        pinch=self.pose.currentText()=='Щипок'
        if pinch: self.direction.setCurrentIndex(0)
        self.direction.setEnabled(not pinch)
        a=list(ACTIONS)[self.action.currentIndex()]
        self.macros.setVisible(a=='macro')
        self.arg.setEnabled(a in ('keys','app'))
        self.browse.setEnabled(a=='app')
        self.arg.setPlaceholderText('ctrl+shift+s' if a=='keys' else 'Путь к .exe' if a=='app' else '')
    def pick(self):
        path=QFileDialog.getOpenFileName(self,'Программа','','Windows (*.exe)')[0]
        if path: self.arg.setText(path)
    def refresh(self):
        self.table.clear()
        for k,(a,arg) in self.rules.items():
            note=' (выкл.)' if k=='pinch' and a=='click' and self.parent().clickMode!=0 else ''
            self.table.addItem(label(k)+'   →   '+ACTIONS[a]+note+('   '+Path(arg).name if arg else ''))
    def select(self,i):
        if i<0:return
        k=list(self.rules)[i]
        a,arg=self.rules[k]
        self.pose.setCurrentIndex(self.keys.index(k if k=='pinch' else k[:4]))
        self.direction.setCurrentIndex(list(DIR).index('' if k=='pinch' else k[4:]))
        self.action.setCurrentIndex(list(ACTIONS).index(a))
        self.arg.setText(arg)
        if a=='macro':self.macros.setCurrentText(arg)
    def reset(self):
        self.rules=defaults()['rules']
        self.refresh()
    def delete(self):
        i=self.table.currentRow()
        if i>=0:
            del self.rules[list(self.rules)[i]]
            self.refresh()
    def add(self):
        def warn(msg): QMessageBox.warning(self,'Проверьте жест',msg)
        pose=self.keys[self.pose.currentIndex()]
        d=list(DIR)[self.direction.currentIndex()]
        a=list(ACTIONS)[self.action.currentIndex()]
        arg=self.arg.text().strip() if a in ('app','keys') else ''
        if a=='macro':
            arg=self.macros.currentText()
            if not arg:return warn('Сначала создайте комбинацию.')
        if a=='app' and (not Path(arg).is_file() or Path(arg).suffix.lower()!='.exe' or not Path(arg).is_absolute()):
            return warn('Выберите существующий EXE.')
        if a=='keys':
            keys=[v.strip().lower() for v in arg.split('+')]
            if len(keys)>5 or 'f8' in keys or any(v not in pyautogui.KEYBOARD_KEYS or pyautogui.platformModule.keyboardMapping.get(v) in (None,0) for v in keys):
                return warn('Используйте до пяти клавиш, например ctrl+alt+m. F8 зарезервирована.')
            arg='+'.join(keys)
        if d and a in ('move','scroll','volume'):
            return warn('Для непрерывной команды выберите удержание.')
        if (d and pose in self.rules) or (not d and any(k.startswith(pose) and k!=pose for k in self.rules)):
            return warn('Удержание и свайпы одной позы конфликтуют. Сначала удалите конфликтующие назначения.')
        self.rules[pose+d]=[a,arg]
        self.refresh()
        self.table.setCurrentRow(list(self.rules).index(pose+d))

