# Secure Device Manager

Secure Device Manager is a professional desktop application built with Python and PySide6, designed for securely managing, wiping, and backing up external storage devices. The software provides an enterprise-grade dark-themed UI, robust hardware interaction capabilities, comprehensive audit logging, and cloud synchronization via Supabase.

## Features

- **Automated Device Detection**: Automatically scans, detects, and lists connected external drives using native OS APIs (WMI on Windows).
- **Secure Data Wiper**: Offers enterprise-grade data sanitization.
- **Automated Certificate Generation**: Generates cryptographically verifiable PDF certificates (using ReportLab) upon successful device wipes.
- **Backup & Restore**: Securely manages data backups for connected devices.
- **Audit Logging**: Maintains a comprehensive, tamper-evident local audit log of all critical actions performed on devices.
- **Cloud Synchronization**: Integrates with Supabase to sync audit logs and certificates securely to the cloud.
- **Modern Dashboard UI**: A fully featured, responsive, dark-themed interface built with PySide6.

## Technology Stack

- **Frontend/GUI**: PySide6 (Qt)
- **Backend/Cloud**: Supabase, SQLAlchemy
- **Cryptography & Security**: `cryptography`, `argon2-cffi`
- **PDF Generation**: `reportlab`
- **System Interactions**: `psutil`, `WMI`, `pywin32` (Windows-specific)
- **Testing**: `pytest`, `pytest-qt`

## Project Architecture

```
secure_device_manager/
├── app/
│   ├── config/         # Application settings and constants
│   ├── core/           # Core engine logic (WipeManager, DeviceDetector, BackupManager, etc.)
│   ├── integrations/   # External integrations (Supabase client, Storage validation)
│   ├── models/         # Data structures and domain models
│   └── ui/             # PySide6 application interface
│       ├── components/ # Reusable UI widgets (Cards, Badges, etc.)
│       ├── styles/     # QSS stylesheets for the dark theme
│       └── views/      # Main application screens (Dashboard, Logs, Wipe, etc.)
├── tests/              # Automated unit and integration tests
├── .env                # Environment variables configuration
├── main.py             # Application entry point
├── requirements.txt    # Python dependencies
├── seed_db.py          # Script for seeding the local database
└── seed_supabase.py    # Script for seeding the Supabase cloud database
```

## Setup & Installation

**1. Clone the repository**
Ensure you have cloned or downloaded the project files to your local machine.

**2. Install Dependencies**
It is recommended to use a virtual environment. Install the required Python packages:
```bash
pip install -r requirements.txt
```

**3. Configuration**
Update the `.env` file with your specific configuration, including your Supabase URL and keys, and any local database paths.

**4. Database Initialization (Optional)**
If you need to populate dummy data for testing or demonstrations, run the seeding scripts:
```bash
python seed_supabase.py
```

**5. Run the Application**
Launch the Secure Device Manager desktop client:
```bash
python main.py
```

## Packaging

To package the application into a standalone Windows Executable (`.exe`), you can use PyInstaller with the provided spec file:
```bash
pyinstaller "Secure Device Manager.spec"
```
The resulting executable will be available in the `dist/` directory.
