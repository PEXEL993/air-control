from PySide6.QtWidgets import *
from PySide6.QtCore import Qt
from editor import button,combo
from engine import ACTIONS,label
import pyautogui as auto
import copy

class Recorder(QDialog):
    def __init__(self,parent):
        super().__init__(parent)
        self.setWindowTitle('AIR   /   Комбинации')
        self.resize(620,520)
        self.bank=copy.deepcopy(parent.cfg.get('macros',{}))
        self.steps=[]
        self.active=False
        body=QVBoxLayout(self)
        body.setSpacing(10)
        body.addWidget(QLabel('Выберите комбинацию или введите новое имя'))
        self.name=combo(self.bank.keys())
        self.name.setEditable(True)
        self.name.setInsertPolicy(QComboBox.NoInsert)
        self.name.lineEdit().setMaxLength(32)
        self.name.activated.connect(self.load)
        body.addWidget(self.name)
        self.list=QListWidget()
        body.addWidget(self.list)
        self.rec=button('●   Записать жесты',self.toggle,'primary')
        body.addWidget(self.rec)
        self.hint=QLabel('При записи команды с камеры добавляются в список без выполнения.\nКлики сохраняют позицию курсора. Клавиши добавляйте вручную.')
        body.addWidget(self.hint)
        row=QHBoxLayout()
        self.options=['keys','click','right','play','mute','volume','scroll','prev','next','min','max']
        self.action=combo(ACTIONS[k] for k in self.options)
        self.arg=QLineEdit()
        self.arg.setPlaceholderText('ctrl+c или 1 / -1')
        for widget in (self.action,self.arg,button('Добавить',self.manual)):row.addWidget(widget)
        body.addLayout(row)
        row=QHBoxLayout()
        self.delay=QSpinBox()
        self.delay.setRange(150,5000)
        self.delay.setValue(500)
        self.delay.setSuffix(' мс')
        for w in [QLabel('Пауза до шага'),self.delay,button('Задать',self.apply_delay),button('Убрать шаг',self.remove),button('Очистить',self.clear)]:
            row.addWidget(w)
        body.addLayout(row)
        row=QHBoxLayout()
        row.addWidget(button('Удалить комбинацию',self.erase))
        row.addWidget(button('Отмена',self.reject))
        row.addWidget(button('Сохранить',self.commit,'primary'))
        body.addLayout(row)
        for b in self.findChildren(QPushButton):b.setAutoDefault(False)
        self.load()
    def load(self,*args):
        self.steps=copy.deepcopy(self.bank.get(self.name.currentText(),[]))
        self.draw()
    def draw(self):
        self.list.clear()
        for i,(ms,a,arg) in enumerate(self.steps):
            value='Позиция '+str([round(v,3) for v in arg]) if a=='move' else str(arg)
            self.list.addItem(f'{i+1:02}    +{ms} мс     {ACTIONS[a]}    {value}')
        self.list.scrollToBottom()
    def apply_delay(self):
        i=self.list.currentRow()
        if i>=0:
            self.steps[i][0]=self.delay.value()
            self.draw()
    def remove(self):
        i=self.list.currentRow()
        if i>=0:self.steps.pop(i);self.draw()
    def clear(self):
        self.steps=[]
        self.draw()
    def toggle(self):
        self.active=not self.active
        self.last=None
        self.cursor=None
        self.parent().engine.__init__()
        self.parent().pointer.reset()
        self.rec.setText('■   Завершить запись' if self.active else '●   Записать жесты')
    def capture(self,event,t):
        if not self.active:return
        a,arg=event
        if a=='move':
            self.cursor=arg
            return
        if a=='macro':return
        if len(self.steps)>=31:
            self.toggle()
            return
        delay=max(150,min(5000,round(1000*(t-self.last)))) if self.last else 400
        if a in ('click','right') and self.cursor:
            self.steps.append([delay,'move',self.cursor])
            delay=150
        self.steps.append([delay,a,arg])
        self.last=t
        self.draw()
    def manual(self):
        if len(self.steps)>=32:return
        a=self.options[self.action.currentIndex()]
        arg=self.arg.text().lower().strip()
        if a=='keys':
            keys=arg.split('+')
            if len(keys)>5 or 'f8' in keys or any(not auto.platformModule.keyboardMapping.get(k) for k in keys):
                return QMessageBox.warning(self,'Клавиши','Пример: ctrl+shift+s. F8 зарезервирована.')
        elif a in ('volume','scroll'):arg=-1 if arg.startswith('-') else 1
        else:arg=''
        self.steps.append([self.delay.value(),a,arg])
        self.draw()
    def erase(self):
        name=self.name.currentText().strip()
        if any(a=='macro' and v==name for a,v in self.parent().cfg['rules'].values()):
            return QMessageBox.warning(self,'Комбинация','Сначала удалите назначение в редакторе жестов.')
        if name in self.bank:
            self.bank.pop(name)
            self.accept()
    def commit(self):
        name=self.name.currentText().strip()
        if not name or not self.steps:
            return QMessageBox.warning(self,'Комбинация','Укажите имя и добавьте хотя бы один шаг.')
        self.bank[name]=self.steps
        self.accept()

