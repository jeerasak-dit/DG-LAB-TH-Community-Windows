"""Offline GUI acceptance smoke; never connects to Bluetooth or a public relay."""
import time
from pathlib import Path
from PySide6.QtCore import QStandardPaths, QLocale
from PySide6.QtWidgets import QApplication
from main import MainWindow, STYLE

QLocale.setDefault(QLocale(QLocale.English,QLocale.UnitedStates))
QStandardPaths.setTestModeEnabled(True)
app=QApplication([]);app.setApplicationName('CoyoteThaiUITest');app.setStyle('Fusion');app.setStyleSheet(STYLE)
window=MainWindow();window.show()
def wait_until(predicate,timeout=5):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        app.processEvents();time.sleep(.01)
        if predicate():return
    raise AssertionError('GUI condition timed out')
window.connect_button.click();wait_until(lambda:window.mode=='demo' and not window.busy)
assert window.nav.currentRow()==1
for target in window.targets:
    target.setValue(50);assert target.value()==50
window.targets[0].setValue(5);window.targets[1].setValue(3)
window.play_button.click();wait_until(lambda:window.playing)
wait_until(lambda:int(window.command_labels[0].text())>0)
assert len(window.playback_plot.history[0])>0
window.stop_button.click();wait_until(lambda:not window.playing and not window.busy)
assert all(x.value()==0 for x in window.targets)
for index in range(window.nav.count()):
    window.nav.setCurrentRow(index);app.processEvents()
    assert window.pages.currentIndex()==index
    window.grab().save(str(Path(__file__).parent.parent/f'ui-page-{index}.png'))
window.wave_name.setText('ทดสอบคลื่น');wave=window.preview();assert wave and wave.name=='ทดสอบคลื่น'
window.android_editor.template.setCurrentIndex(9);window.android_editor.load_preset()
assert window.android_editor.model.compile().frames==window.waves[9].frames
window.android_editor.add_section();assert len(window.android_editor.model.sections)==2
window.android_editor.remove_section();assert len(window.android_editor.model.sections)==1
window.android_editor.speed.setCurrentIndex(2);assert window.android_editor.model.speed==4
assert [s.absolute for s in window.settings_panel.settings()]==[100,200]
window.settings_panel.widgets[0]['auto'].setChecked(True)
assert window.settings_panel.settings()[0].auto
window.add_segment();assert len(window.sequence[0])==1
window.remove_segment()  # no row selected: no destructive action
assert window.audio_panel.source() is None
assert not window.hardware_apply.isEnabled()
window.audio_panel.mode.setCurrentIndex(1)
assert window.audio_panel.source().mode=='live'
window.audio_panel.mode.setCurrentIndex(0)
assert window.device_tabs.count()==4 and window.wave_tabs.count()==2
window.dials[0].setValue(14)
assert window.targets[0].value()==14
window.limits[0].setValue(9)
assert window.dials[0].maximum()==9 and window.targets[0].value()==9
window.android_editor.point_graph.edited.emit(0,33)
assert window.android_editor.model.sections[0].points[0].level==33
window.apply_shortcuts({'a_down':'F7'})
assert len(window.shortcut_bindings)==1
window.shortcut_bindings[0].activated.emit()
assert window.targets[0].value()==8
captured=[]
window.save_json=lambda doc,filename:captured.append(doc)
window.duration.setValue(12)
window.save_session()
assert captured
window.duration.setValue(3)
window.apply_session(captured[0])
assert window.duration.value()==12 and window.targets[0].value()==0 and window.dials[0].value()==0
from PySide6.QtWidgets import QScrollArea, QTabWidget
window.resize(1344,800)
window.theme_choice.setCurrentIndex(2)
window.language_choice.setCurrentIndex(1)
assert window.nav.item(1).text()=='Playback'
assert window.play_button.text().endswith('Start from Zero')
def check_pages():
    from PySide6.QtWidgets import QAbstractScrollArea
    def traverse(container):
        app.processEvents()
        assert container.height()>=container.minimumSizeHint().height(),('Page height',window.nav.currentRow(),container.height(),container.minimumSizeHint().height())
        for view in container.findChildren(QAbstractScrollArea):
            if view.isVisible():
                assert not view.verticalScrollBar().isVisible() and not view.horizontalScrollBar().isVisible()
        tabs=next((tab for tab in container.findChildren(QTabWidget) if tab.isVisible()),None)
        if tabs:
            for i in range(tabs.count()):
                tabs.setCurrentIndex(i)
                traverse(tabs.widget(i))
    for index in range(window.nav.count()):
        window.nav.setCurrentRow(index)
        traverse(window.pages.currentWidget())
    window.nav.setCurrentRow(0);window.device_tabs.setCurrentIndex(0)
    assert window.mode_combo.count()==2
    window.mode_combo.setCurrentIndex(1);app.processEvents()
    assert window.latest_button.isVisible()
    window.mode_combo.setCurrentIndex(0)
check_pages()
window.nav.setCurrentRow(1);app.processEvents()
window.grab().save('work/play-en-light.png')
window.language_choice.setCurrentIndex(0)
assert window.nav.item(1).text()=='เล่น'
window.theme_choice.setCurrentIndex(1)
check_pages()
window.nav.setCurrentRow(1);app.processEvents()
window.grab().save('work/play-th-dark.png')
window.nav.setCurrentRow(2)
window.wave_tabs.setCurrentIndex(0)
first_tag=window.waves[0].tags[0]
window.tag_filter.setCurrentIndex(window.tag_filter.findData(first_tag))
assert window.library_wave.count()>0
assert all(first_tag in window.waves[window.library_wave.itemData(i)].tags for i in range(window.library_wave.count()))
choice=window.selected_library_index()
window.assign_wave(1)
assert window.wave_select[1].currentIndex()==choice
window.nav.setCurrentRow(2)
for i in range(window.wave_tabs.count()):
    window.wave_tabs.setCurrentIndex(i);app.processEvents()
    page=window.wave_tabs.currentWidget()
    assert not isinstance(page,QScrollArea)
    assert page.height()>=page.minimumSizeHint().height(),(i,page.height(),page.minimumSizeHint().height())
assert not window.findChildren(QScrollArea)
window.sequence[0]=[(window.waves[0],30,None)]*21
window.refresh_sequence(20)
assert window.sequence_pages.index==2 and not window.sequence_table.isRowHidden(20)
from android_wave import Point
window.android_editor.model.sections[0].points=[Point(30,1) for _ in range(32)]
window.android_editor.load_section(31)
assert not window.android_editor.points.isRowHidden(31) and window.android_editor.points.isRowHidden(0)
for i in range(60):window.log('x'*360)
assert window.log_pages.index>1
window.audio_panel.mode.setCurrentIndex(3)
assert window.audio_panel.source().mode=='loopback'
window.audio_panel.mode.setCurrentIndex(0)
window.save_recent();app.processEvents()
assert window.recent_dialog is not None and not window.recent_dialog.isModal()
window.recent_dialog.reject()
check_pages()
assert window.nav.item(3).text()=='Funscript'
assert window.pages.widget(3) is window.funscript_panel
assert window.playback_tabs.count()==3
window.funscript_panel.set_file('test.funscript',{'L0':((0,0),(.5,1),(1,.1))})
window.funscript_panel.activated.emit()
assert window.play_mode.currentIndex()==2 and window.wave_select[0].isEnabled()
window.play_mode.setCurrentIndex(0)
window.targets[0].setValue(4)
window.channel_power[0].setChecked(False)
assert window.targets[0].value()==0 and not window.dials[0].isEnabled()
window.channel_power[0].setChecked(True)
assert window.targets[0].value()==0 and window.dials[0].isEnabled()
window.close();wait_until(lambda:window.allow_close)
window.runner.thread.join(4)
assert not window.runner.thread.is_alive()
print('GUI smoke passed: seven sections, demo start/ramp/stop, Android presets/editor/settings, audio settings, hardware disabled in demo, clean exit.')
