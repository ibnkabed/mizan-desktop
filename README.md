# Mizan Desktop

Your whole monthly budget on one screen, for Windows and Mac: income, savings, expenses, transfers, bills and tasks, each one linked to the others.

[![Mizan in one minute (watch on YouTube)](docs/demo.gif)](https://youtu.be/4E5q9YGBzPI)

[![Download Mizan for Windows](https://img.shields.io/badge/Download-Windows-1E5BD8?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/ibnkabed/mizan-desktop/releases/latest/download/Mizan-Desktop.exe) [![Download Mizan for Mac](https://img.shields.io/badge/Download-Mac-111111?style=for-the-badge&logo=apple&logoColor=white)](https://github.com/ibnkabed/mizan-desktop/releases/latest/download/Mizan-Desktop-Mac.dmg)

[Website](https://mizan-desktop.pages.dev) · [Watch the video on YouTube](https://youtu.be/4E5q9YGBzPI) · Free and open source

## What it does

- **Everything in view.** Three columns show the month at once, and a strip at the top keeps the six numbers that matter.
- **The margin counts itself.** Whatever your expenses leave is always shown in the last row, as you type.
- **Sections that know each other.** Give an expense a source, such as «Bills», and the transfer with the same source adds itself up. Your first transfer follows your monthly savings.
- **A surplus that moves.** ▲ sends part of it to this month's margin, ▼ to your savings, and the margin can send what is left back to it.
- **One month's exception.** Change an amount for this month only, and keep the usual one.
- **Tasks with their own money.** Group the year's purchases, tick what is done, and see what is left to pay.
- **Ready rows at zero.** Rename, recolour, drag or delete any of them, or start empty. Undo goes back a hundred steps.
- **English and Arabic,** dark and light.

![Mizan's window with sample figures](docs/window.png)

## Private by design

No account, no cloud, no ads, no tracking. Your budget is one file on your computer; Settings opens its folder, saves a backup and brings one back, on another computer too. A backup from [Mizan for iPhone and Android](https://github.com/ibnkabed/mizan-app) opens here as well. Nothing is sent anywhere: the only link that leaves the app is Support, which opens in your browser and tells the page the app's name, version, system and language.

Where the file is: `%APPDATA%\IbnKabed\Mizan Desktop` on Windows, `~/Library/Application Support/Mizan Desktop` on a Mac.

## Install

**Windows 10 or 11.** Open `Mizan-Desktop.exe`; there is nothing to install. It carries no paid signing certificate, so if Windows shows a warning, press **More info**, then **Run anyway**.

**Mac with Apple silicon, macOS 12 or later.** Open `Mizan-Desktop-Mac.dmg` and drag Mizan to Applications. The first time, open **System Settings › Privacy & Security** and press **Open Anyway**.

## Support

A question, a fault or an idea: [Support](https://ibnkabed-support.pages.dev/?app=mizan-desktop&lang=en). No account needed.

## For developers

The window is the system's own web view (WebView2 on Windows, WebKit on a Mac) around one local page, in Python with [pywebview](https://pywebview.flowrl.com).

```
pip install -r app/requirements.txt -r app/requirements-dev.txt
python app/main.py                 # set MIZAN_DATA to a folder of its own for a trial
cd app && python -m pytest tests
python tools/build_windows.py      # Windows: dist/Mizan-Desktop.exe
python mac/build.py                # Mac: mac/dist/Mizan-Desktop-Mac.dmg
```

## License

[MIT](LICENSE). Copyright (c) 2026 IbnKabed. The Cairo font is under the SIL Open Font License (`app/static/fonts/OFL.txt`).
