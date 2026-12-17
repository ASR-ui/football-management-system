CREATE DATABASE IF NOT EXISTS football_academy;
USE football_academy;

CREATE TABLE IF NOT EXISTS programs(
    program_id INT PRIMARY KEY AUTO_INCREMENT,
    program_name VARCHAR(100) UNIQUE NOT NULL,   
    duration INT,                                
    fees DECIMAL(10,2)
);

CREATE TABLE IF NOT EXISTS coaches(
    coach_id INT PRIMARY KEY AUTO_INCREMENT,
    coach_name VARCHAR(100) NOT NULL,
    mobile VARCHAR(15) UNIQUE NOT NULL,
    email VARCHAR(100),
    specialization VARCHAR(100),                 
    joining_date DATE
);

CREATE TABLE IF NOT EXISTS batches(
    batch_id INT PRIMARY KEY AUTO_INCREMENT,
    batch_name VARCHAR(100) NOT NULL,
    timing VARCHAR(20),                          
    start_date DATE,
    program_id INT NOT NULL,
    coach_id INT,
    FOREIGN KEY (program_id) REFERENCES programs(program_id),
    FOREIGN KEY (coach_id) REFERENCES coaches(coach_id)
);

CREATE TABLE IF NOT EXISTS players(
    player_id INT PRIMARY KEY AUTO_INCREMENT,
    player_name VARCHAR(100) NOT NULL,
    mobile VARCHAR(15) UNIQUE NOT NULL,
    email VARCHAR(100),
    address TEXT,
    position VARCHAR(20),                        
    admission_date DATE NOT NULL,
    program_id INT NOT NULL,
    batch_id INT NOT NULL,
    FOREIGN KEY (program_id) REFERENCES programs(program_id),
    FOREIGN KEY (batch_id) REFERENCES batches(batch_id)
);

CREATE TABLE IF NOT EXISTS attendance(
    attendance_id INT PRIMARY KEY AUTO_INCREMENT,
    player_id INT NOT NULL,
    batch_id INT NOT NULL,
    attendance_date DATE NOT NULL,
    status VARCHAR(10) NOT NULL,                 
    FOREIGN KEY (player_id) REFERENCES players(player_id),
    FOREIGN KEY (batch_id) REFERENCES batches(batch_id)
);

CREATE TABLE IF NOT EXISTS fees(
    fee_id INT PRIMARY KEY AUTO_INCREMENT,
    player_id INT NOT NULL UNIQUE,
    total_fee DECIMAL(10,2) NOT NULL,
    paid_amount DECIMAL(10,2) DEFAULT 0,
    pending_amount DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (player_id) REFERENCES players(player_id)
);

-- Login accounts. role is 'owner' (full access) or 'staff' (limited access).
-- Passwords are stored as SHA-256 hashes, never as plain text.
CREATE TABLE IF NOT EXISTS users(
    user_id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(64) NOT NULL,
    role VARCHAR(10) NOT NULL
);
