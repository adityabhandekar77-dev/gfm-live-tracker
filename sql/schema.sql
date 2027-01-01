DROP DATABASE IF EXISTS gfm_system;
CREATE DATABASE gfm_system;
USE gfm_system;


-- 1. Teachers(GFM)
CREATE TABLE teachers (
    gfm_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    department VARCHAR(100) NOT NULL,
    phone VARCHAR(20)

);

-- 2. Students (1:N to a GFM)
CREATE TABLE students (
    roll_no VARCHAR(20) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    gfm_id INT NOT NULL,
    CONSTRAINT fk_students_gfm
        FOREIGN KEY (gfm_id) REFERENCES teachers(gfm_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
);

-- 3. Subjects (Total lectures conducted for attendance %)
CREATE TABLE subjects (
    subject_id INT AUTO_INCREMENT PRIMARY KEY,
    subject_name VARCHAR(100) NOT NULL UNIQUE,
    total_lectures INT NOT NULL DEFAULT 0,
    CONSTRAINT  chk_total_lectures CHECK (total_lectures >= 0)

);

-- 4. Attendance (per student, subject, and date)
CREATE TABLE attendance (
    att_id INT AUTO_INCREMENT PRIMARY KEY,
    roll_no VARCHAR(20) NOT NULL,
    subject_id INT NOT NULL,
    att_date DATE NOT NULL,
    status ENUM('Present', 'Absent') NOT NULL,
    CONSTRAINT uq_attendance_entry UNIQUE (roll_no, subject_id, att_date),
    CONSTRAINT fk_att_student
        FOREIGN KEY (roll_no) REFERENCES students(roll_no)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    CONSTRAINT fk_att_subject
        FOREIGN KEY (subject_id) REFERENCES subjects(subject_id)
        ON UPDATE CASCADE
        ON DELETE CASCADE
);

-- 5. Assignments
CREATE TABLE assignments (
    assign_id INT AUTO_INCREMENT PRIMARY KEY,
    roll_no VARCHAR(20) NOT NULL,
    subject_id INT NOT NULL,
    title VARCHAR(150) NOT NULL,
    status ENUM('Submitted', 'Pending') NOT NULL DEFAULT 'Pending',
    marks INT NOT NULL DEFAULT 0,
    CONSTRAINT chk_assign_marks CHECK (marks >= 0),
    CONSTRAINT fk_assign_student
        FOREIGN KEY (roll_no) REFERENCES students(roll_no)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    CONSTRAINT fk_assign_subject
        FOREIGN KEY (subject_id) REFERENCES subjects(subject_id)
        ON UPDATE CASCADE
        ON DELETE CASCADE    
);

--- DATA (1 GFM + 10 students)

INSERT INTO teachers (name, department, phone) VALUES
('Prof. Deshmukh', 'Computer Engineering', '9835735325');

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



SHOW TABLES;
SELECT * FROM teachers;
SELECT * FROM students;
