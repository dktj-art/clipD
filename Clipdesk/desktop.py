"""Native app entry point. Starts the local service and opens a private webview."""
import fcntl
import json
import logging
import os
import socket
import sys
import threading
import time
from pathlib import Path
from urllib.request import Request, urlopen


def main():
    import certifi
    # A clean Mac has no Homebrew/Python certificate store. Bundle our own roots.
    os.environ.setdefault('SSL_CERT_FILE', certifi.where())
    import webview
    directory = Path.home() / 'Library/Application Support/Clipdesk'
    directory.mkdir(parents=True, exist_ok=True)
    os.environ['CLIPDESK_DATA'] = str(directory)
    logging.basicConfig(filename=directory/'desktop.log', level=logging.INFO)
    lock = (directory/'app.lock').open('w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        webview.create_window('Clipdesk', html='<h2>Clipdesk is already open</h2><p>Quit the existing Clipdesk completely with Command-Q, then open the updated app from Applications.</p>', width=450, height=200)
        webview.start()
        return
    try:
        import uvicorn
        import app
        port = int(os.getenv('CLIPDESK_PORT','8765'))
        with socket.socket() as probe:
            probe.bind(('127.0.0.1',port))
        config = uvicorn.Config(app.app, host='127.0.0.1', port=port, access_log=False, log_level='warning')
        server = uvicorn.Server(config)
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        for _ in range(100):
            try:
                with urlopen(Request(f'http://127.0.0.1:{port}/api/health', headers={'Authorization':'Bearer '+app.TOKEN}), timeout=1) as response:
                    if response.status == 200: break
            except OSError:
                time.sleep(.1)
        else:
            raise RuntimeError('The local service did not start. Check desktop.log in your Clipdesk data folder.')
        webview.settings['ALLOW_DOWNLOADS'] = True
        class DesktopBridge:
            def choose_model_packs(self):
                selected = webview.windows[0].create_file_dialog(webview.FileDialog.OPEN, allow_multiple=True, file_types=('Model packs (*.zip)',))
                if not selected:
                    return {'imported': []}
                return {'imported': app.ENGINE.import_archives(selected)}

            def choose_model_folder(self):
                selected = webview.windows[0].create_file_dialog(webview.FileDialog.FOLDER)
                if not selected:
                    return {'imported': []}
                return {'imported': app.ENGINE.import_folder(selected[0])}

        webview.create_window('Clipdesk',f'http://127.0.0.1:{port}/?token='+app.TOKEN, js_api=DesktopBridge(),
            width=1380,height=900,min_size=(900,650),background_color='#0d1017')
        # Each launch gets fresh browser assets; projects, credentials and models stay in Application Support.
        webview.start(private_mode=True)
        server.should_exit=True
        app.ENGINE.stop()
        thread.join(timeout=3)
    except Exception as exc:
        logging.exception('Desktop startup failed')
        import html
        webview.create_window('Clipdesk — startup',html='<h2>Clipdesk needs attention</h2><p>'+html.escape(str(exc))+'</p>',width=600,height=300)
        webview.start()
    finally:
        lock.close()


if __name__ == '__main__':
    main()
