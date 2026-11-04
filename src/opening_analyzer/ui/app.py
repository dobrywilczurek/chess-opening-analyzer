import asyncio
import sys

import qasync
from PySide6.QtWidgets import QApplication

from opening_analyzer.ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    loop = qasync.QEventLoop(app)
    asyncio.set_event_loop(loop)

    closing = asyncio.Event()
    app.aboutToQuit.connect(closing.set)

    window = MainWindow()
    window.show()

    with loop:
        loop.create_task(window.start_engine())
        loop.run_until_complete(closing.wait())
        loop.run_until_complete(window.shutdown())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())