CREATE DATABASE svp_chatbot;
USE svp_chatbot;

CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    email VARCHAR(100),
    password VARCHAR(100)
);

CREATE TABLE college_info (
    id INT AUTO_INCREMENT PRIMARY KEY,
    question VARCHAR(255),
    answer TEXT
);

CREATE TABLE chat_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user VARCHAR(100),
    message TEXT,
    sender VARCHAR(10)
);

CREATE TABLE photos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    category VARCHAR(100),
    photo_path VARCHAR(255),
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE password_reset (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(100),
    otp VARCHAR(6),
    expires_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO college_info (question, answer) VALUES
('fees', 'The annual diploma fee is ₹15,000'),
('courses', 'Courses offered: Civil, Mechanical, Electrical, Electronics, Computer Science'),
('exams', 'Semester exams are conducted as per board schedule'),
('holidays', 'Holidays are announced on the notice board');
