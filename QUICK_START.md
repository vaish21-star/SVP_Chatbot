# Quick Setup Checklist ✅

## 1. Email Configuration (REQUIRED)
- [ ] Enable 2-FA on your Gmail account
- [ ] Generate App-Specific Password at myaccount.google.com/apppasswords
- [ ] Update `app.py` lines 24-25 with your Gmail and app password
- [ ] Test by requesting OTP in forgot password flow

## 2. Database Setup
- [ ] Run `mysql -u root -p < sql/init.sql`
- [ ] Verify `password_reset` table exists with: `DESCRIBE password_reset;`

## 3. Admin Credentials
- **Username**: `admin`
- **New Password**: `Admin@SVP2026`

## 4. Run the Application
```bash
# Navigate to project folder
cd c:\Users\aishu\vs\SVP_ChatBot

# Start Flask app
python app.py
```

## 5. Test Features
- [ ] Student Login (email + password)
- [ ] Student Signup
- [ ] Forgot Password (should send OTP to email)
- [ ] Admin Login (admin / Admin@SVP2026)
- [ ] Admin Dashboard (photo upload, info management)
- [ ] Chat with photos request

## Important Notes
⚠️ Email configuration is REQUIRED for forgot password to work
⚠️ Use app-specific password, NOT your actual Gmail password
⚠️ OTP valid for 10 minutes only
⚠️ Password minimum length: 6 characters

## Troubleshooting
- OTP not received? Check EMAIL_ADDRESS and EMAIL_PASSWORD in app.py
- Database error? Ensure password_reset table exists
- Login not working? Check users table has the email/password
