"""Capture existing Qt split UI using only actual Aseprite synthetic inspection."""
import argparse
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from split_dialog import SplitDialog
import split_engine as engine
from test_nested_split import EXAMPLES, create_sprite, reorder_fixture


def capture(executable,output):
    app=QApplication([])
    output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='atm_nested_ui_') as temp:
        root=Path(temp)
        source=create_sprite(executable,root,'Nested_Example.aseprite',EXAMPLES,metadata=False)
        reorder_fixture(source,[6,1,0,2,3,4,5])
        record=engine.inspect_file(source,executable)
        assert record.status=='ready' and record.details['max_outputs']==3,record
        record.source='C:/Example/Nested_Example.aseprite'
        dialog=SplitDialog(None,[record.source],str(executable),auto_inspect=False)
        dialog.worker=SimpleNamespace(inspect_only=True)
        dialog._receive_result(0,record)
        dialog._finished()
        dialog.resize(1000,850)
        dialog.show()

        def save(name):
            QTest.qWait(40)
            assert dialog.grab().save(str(output/(name+'.png')))

        dialog.output_count.setValue(3)
        save('automatic')
        dialog.output_count.setValue(4)
        save('output-limit')
        dialog.manual_radio.setChecked(True)
        for row in range(dialog.tag_table.rowCount()):
            item=dialog.tag_table.item(row,0)
            if item.flags() & Qt.ItemFlag.ItemIsEnabled:
                item.setCheckState(Qt.CheckState.Checked)
        save('manual')
        dialog.close()
    app.processEvents()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('executable',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    capture(args.executable,args.output)
