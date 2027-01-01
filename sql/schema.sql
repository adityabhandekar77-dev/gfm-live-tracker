DROP DATABASE IF EXISTS gfm_system;
CREATE DATABASE gfm_system;
USE gfm_system;


-- 1. Teachers(GFM)
CREATE TABLE teachers (
    gfm_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    subject_name VARCHAR(100) NOT NULL UNIQUE,
    total_lectures INT NOT NULL DEFAULT 0 CHECK (total_lectures >= 0),
    password_hash CHAR(64) NOT NULL
);

-- 2. Students (1:N to a GFM)
CREATE TABLE students (
    roll_no VARCHAR(20) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    gfm_id INT NOT NULL,
    FOREIGN KEY (gfm_id) REFERENCES teachers (gfm_id) ON DELETE RESTRICT
);


-- 3. Attendance (Linked to Student + Teacher/Subject)
CREATE TABLE attendance (
    att_id INT AUTO_INCREMENT PRIMARY KEY,
    roll_no VARCHAR(20) NOT NULL,
    gfm_id INT NOT NULL,
    att_date DATE NOT NULL,
    status ENUM('Present', 'Absent') NOT NULL,
    UNIQUE (roll_no, gfm_id, att_date),
    FOREIGN KEY (roll_no) REFERENCES students(roll_no) ON DELETE CASCADE,
    FOREIGN KEY (gfm_id) REFERENCES teachers(gfm_id) ON DELETE CASCADE
);

-- 4. Assignments
CREATE TABLE assignments (
    assign_id INT AUTO_INCREMENT PRIMARY KEY,
    roll_no VARCHAR(20) NOT NULL,
    gfm_id INT NOT NULL,
    title VARCHAR(150) NOT NULL,
    assigned_date DATE NOT NULL, due_date DATE NOT NULL,
    status ENUM('Submitted', 'Pending') NOT NULL DEFAULT 'Pending',
    marks INT NOT NULL DEFAULT 0 CHECK (marks >= 0),
    FOREIGN KEY (roll_no) REFERENCES students(roll_no) ON DELETE CASCADE,
    FOREIGN KEY (gfm_id) REFERENCES teachers(gfm_id) ON DELETE CASCADE
    
);

-- 5. Exams (Linked to Student + Teacher/Subject)
CREATE TABLE exams (
    exam_id INT AUTO_INCREMENT PRIMARY KEY,
    roll_no VARCHAR(20) NOT NULL,
    gfm_id INT NOT NULL,
    exam_type VARCHAR(50) NOT NULL,
    marks_scored DECIMAL(5,2) NOT NULL CHECK (marks_scored >= 0),
    max_marks DECIMAL(5,2) NOT NULL CHECK (max_marks > 0),
    CHECK (marks_scored <= max_marks),
    UNIQUE (roll_no, gfm_id, exam_type),
    FOREIGN KEY (roll_no) REFERENCES students(roll_no) ON DELETE CASCADE,
    FOREIGN KEY (gfm_id) REFERENCES teachers(gfm_id) ON DELETE CASCADE
);



INSERT INTO teachers (name, subject_name, total_lectures, password_hash) VALUES
    ('Prof. Sneha', 'DBMS', 0, SHA2('sneha123', 256)),
    ('Prof. Deshmukh', 'DSA', 0, SHA2('deshmukh123', 256));


INSERT INTO students (roll_no, name, gfm_id) VALUES
    ('CS01', 'Aarav Patil', 1),
    ('CS02', 'Diya Kulkarni', 1),
    ('CS03', 'Rohan Joshi', 1),
    ('CS04', 'Sneha More', 1),
    ('CS05', 'Kabir Shinde', 1),
    ('CS06', 'Ananya Pawar', 1),
    ('CS07', 'Vihaan Gaikwad', 1),
    ('CS08', 'Meera Jadhav', 1),
    ('CS09', 'Aditya Kale', 1),
    ('CS10', 'Tanvi Sawant', 1);


INSERT INTO students (roll_no, name, gfm_id) VALUES
    ('CS11', 'Omkar Bhosale', 2),
    ('CS12', 'Priya Deshpande', 2),
    ('CS13', 'Siddharth Nair', 2),
    ('CS14', 'Ishita Verma', 2),
    ('CS15', 'Pranav Chavan', 2),
    ('CS16', 'Riya Gokhale', 2),
    ('CS17', 'Yashwant Mali', 2),
    ('CS18', 'Neha Kulkarni', 2),
    ('CS19', 'Arjun Mehta', 2),
    ('CS20', 'Kavya Joshi', 2);
    
 