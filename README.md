# ZEN: Training Institute Management System

A full-stack web app for running a training institute: courses, batches, attendance, assignments, projects, fee payments, certificates and chat, with separate dashboards for **admins**, **trainers** and **students**.

**Live demo:** https://zen-software.onrender.com

> Hosted on Render's free tier, so the first load after a quiet period can take about a minute.

![Landing page](docs/screenshots/landing.png)

## Demo logins

| Role | Username | Password |
|---|---|---|
| Student | `karthik7@gmail.com` | `karthikzen` |
| Student | `demo_arjun` | `Demo@1234` |
| Trainer | `srinivas7@gmail.com` | `srinivaszen` |

All data in the demo is fake. The admin account is private.

## Features

**Students**
- Dashboard with batches, attendance percentage and upcoming work
- Submit assignments and follow project progress
- **Pay course fees online** with Razorpay (test mode) and get an instant receipt
- Download graded certificates as PDFs once a course is completed
- Chat with trainers and get in-app notifications

**Trainers**
- See their batches and mark attendance in seconds
- Create assignments, review submissions, give marks and feedback
- Manage student projects
- Chat with students and admins

**Admins**
- Manage students, trainers, courses and batches
- Record payments, track dues and issue certificates
- View attendance overview across batches

## Online fee payment (Razorpay test mode)

Students click **Pay now** on their Payments page and a real Razorpay checkout opens. No real money moves.

- The server creates the order, so the amount can't be changed in the browser.
- After payment, the server **verifies Razorpay's signature** before recording anything.
- A receipt is generated and the pending balance updates straight away.

Test details for the popup:

- Card: `4111 1111 1111 1111`, any future expiry, any CVV, any OTP
- UPI: `success@razorpay`

![Pay now](docs/screenshots/payment.png)

## Tech stack

| Layer | Technology |
|---|---|
| Language | Python |
| Backend | Django |
| Frontend | HTML5, CSS3, JavaScript |
| CSS framework | Bootstrap 5 |
| Database | PostgreSQL (Django ORM) |
| Authentication | Django Authentication, role-based access |
| Payments | Razorpay (test mode) |
| Certificates | ReportLab (landscape A4 PDFs) |
| File uploads | Django file handling (profile photos) |
| Static files | WhiteNoise |
| Server | Gunicorn |
| Deployment | Render (web service + PostgreSQL) |
| Version control | Git + GitHub |

## Screenshots

| Admin dashboard | Students |
|---|---|
| ![Admin dashboard](docs/screenshots/admin-dashboard.png) | ![Students](docs/screenshots/students.png) |

| Student payments | Receipt |
|---|---|
| ![Student payments](docs/screenshots/my-payments.png) | ![Receipt](docs/screenshots/receipt.png) |

| Certificate | Trainer attendance |
|---|---|
| ![Certificate](docs/screenshots/certificate.png) | ![Attendance](docs/screenshots/attendance.png) |

## Run it locally

Requires Python 3 and PostgreSQL.

```bash
git clone https://github.com/monishakmurthy7/Zen-Software.git
cd Zen-Software
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

Create a `.env` file in the project root (no quotes, no spaces around `=`):

```
SECRET_KEY=any-long-random-string
DEBUG=True
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/zen
RAZORPAY_KEY_ID=rzp_test_xxxxxxxx
RAZORPAY_KEY_SECRET=your_test_secret
```

Get free test keys from the Razorpay dashboard (Test Mode, then Account & Settings, then API Keys).

Create the database, load the demo data and photos, and start the server:

```bash
python src/manage.py migrate
python src/manage.py loaddata data.json
python src/manage.py attach_photos --force
python src/manage.py runserver
```

Then open http://127.0.0.1:8000/

## Deployment

The repo includes a `build.sh` that Render runs on every deploy. It installs packages, collects static files, runs migrations, loads the demo data on the first deploy and re-attaches profile photos.

- Build command: `bash build.sh`
- Start command: `gunicorn --chdir src config.wsgi`
- Environment variables: `DATABASE_URL`, `SECRET_KEY`, `DEBUG=False`, `PYTHON_VERSION`, `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`

On the free tier, uploaded files don't persist between deploys, which is why the profile photos are re-attached from `seed_photos/` each time. A production setup would use cloud storage.

## Roadmap

- Real-time notifications with Django Channels and Redis (currently the bell polls every 30 seconds)
- Excel reports with Pandas and OpenPyXL
- Automated tests with Pytest
- Admin "Reset password" button

## Author

Built by Monisha as a full-stack project.
