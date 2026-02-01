# SVP Chatbot - Setup Guide for Email Configuration

## Recent Updates ✅

### 1. **Admin Password Changed**
   - **Old Password**: `admin123` (Exposed in data breach - SECURITY RISK)
   - **New Password**: `Admin@SVP2026` (Strong password)
   - **Location**: `app.py` line 34

### 2. **Forgot Password Feature Added** 🔐
   - Students can now reset their password via OTP email verification
   - Features:
     - Click "Forgot Password?" link on login page
     - Enter email to receive 6-digit OTP
     - Verify OTP and set new password
     - OTP expires after 10 minutes
     - Password reset saved to database

### 3. **New Database Table**
   - `password_reset` table created with fields:
     - `id`: Primary key
     - `email`: User email
     - `otp`: 6-digit verification code
     - `expires_at`: OTP expiration timestamp
     - `created_at`: Record creation time

## ⚠️ CRITICAL: Email Configuration Required

To enable the forgot password feature, you MUST configure Gmail SMTP credentials in `app.py`.

### Steps to Configure:

#### Step 1: Enable 2-Factor Authentication on Gmail
1. Go to [myaccount.google.com](https://myaccount.google.com)
2. Click "Security" in the left sidebar
3. Enable "2-Step Verification"

#### Step 2: Generate App-Specific Password
1. Go to [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
2. Select "Mail" and "Windows Computer" (or your device)
3. Generate a new app password (16 characters)
4. Copy the generated password

#### Step 3: Update app.py
Open `app.py` and find lines 24-25:

```python
EMAIL_ADDRESS = 'your_email@gmail.com'  # Change this to your email
EMAIL_PASSWORD = 'your_app_password'    # Change this to your app-specific password
```

Replace with:
```python
EMAIL_ADDRESS = 'your.email@gmail.com'  # Your Gmail address
EMAIL_PASSWORD = 'xxxx xxxx xxxx xxxx'  # The 16-char app password from Step 2
```

**Example:**
```python
EMAIL_ADDRESS = 'svp.chatbot@gmail.com'
EMAIL_PASSWORD = 'abcd efgh ijkl mnop'
```

### Important Notes:
- ⚠️ **DO NOT** use your actual Gmail password
- ⚠️ **DO NOT** commit these credentials to version control
- ⚠️ Keep the app-specific password secure
- The app uses Gmail SMTP server: `smtp.gmail.com` on port 587 with TLS

## Testing the Forgot Password Feature

1. Start the Flask app: `python app.py`
2. Navigate to [http://localhost:5000](http://localhost:5000)
3. Click "Forgot Password?" on the login page
4. Enter a registered student email
5. Check your email for the OTP
6. Enter the OTP and set a new password
7. Login with the new password

## Database Requirements

Make sure you've run the SQL initialization:

```sql
mysql -u root -p < sql/init.sql
```

Or if database exists, add the `password_reset` table:

```sql
USE svp_chatbot;

CREATE TABLE password_reset (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(100),
    otp VARCHAR(6),
    expires_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## API Endpoints (Backend)

### 1. Send OTP
- **Endpoint**: `POST /api/forgot-password`
- **Payload**: `{"email": "student@example.com"}`
- **Response**: `{"success": true, "message": "OTP sent to your email"}`

### 2. Verify OTP & Reset Password
- **Endpoint**: `POST /api/reset-password`
- **Payload**: 
  ```json
  {
    "email": "student@example.com",
    "otp": "123456",
    "password": "new_password"
  }
  ```
- **Response**: `{"success": true, "message": "Password reset successfully"}`

## Admin Login Credentials

**Username**: `admin`  
**Password**: `Admin@SVP2026`

⚠️ These are hardcoded in `app.py` - consider using environment variables in production.

## Features Summary

| Feature | Status | Notes |
|---------|--------|-------|
| Student Login | ✅ Active | Email & password required |
| Student Signup | ✅ Active | New user registration |
| Forgot Password | ✅ Active | Requires email configuration |
| OTP Verification | ✅ Active | 10-minute expiration |
| Admin Login | ✅ Active | Updated credentials |
| Admin Dashboard | ✅ Active | Info & photo management |
| Photo Upload | ✅ Active | Multiple files, PNG/JPG support |
| Chat with Bot | ✅ Active | Intent detection for photos/fees/courses |

## Troubleshooting

### OTP not received?
- Check EMAIL_ADDRESS and EMAIL_PASSWORD are correct
- Ensure 2-FA is enabled on Gmail account
- Verify app-specific password (not Gmail password)
- Check spam/junk folder

### "Failed to send OTP" error?
- Verify Flask app console for detailed error message
- Check EMAIL_ADDRESS format (must be valid Gmail)
- Ensure internet connection is working

### OTP expired message?
- OTP is valid for 10 minutes
- Request a new OTP after 10 minutes

## Next Steps (Optional Enhancements)

1. **Email Templates**: Customize OTP email design
2. **Rate Limiting**: Add limit to OTP requests (prevent spam)
3. **Password Hashing**: Hash passwords before storing (security best practice)
4. **SMS OTP**: Add SMS as alternative to email
5. **Remember Me**: Add "Remember this device" option
6. **Environment Variables**: Move credentials to `.env` file

---

**Last Updated**: 2024  
**Version**: 2.0 (With Email OTP Support)
