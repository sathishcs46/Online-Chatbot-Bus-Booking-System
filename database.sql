-- MySQL schema for Online Chatbot Bus Booking System (TCMAPY1521)
CREATE DATABASE IF NOT EXISTS busbot CHARACTER SET utf8mb4;
USE busbot;

DROP TABLE IF EXISTS booked_seats;
DROP TABLE IF EXISTS bookings;
DROP TABLE IF EXISTS schedules;
DROP TABLE IF EXISTS buses;
DROP TABLE IF EXISTS routes;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(80) NOT NULL,
  email VARCHAR(120) NOT NULL UNIQUE,
  phone VARCHAR(15) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  is_admin TINYINT(1) NOT NULL DEFAULT 0,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE routes (
  id INT AUTO_INCREMENT PRIMARY KEY,
  source VARCHAR(60) NOT NULL,
  destination VARCHAR(60) NOT NULL,
  distance_km INT NOT NULL,
  fare DECIMAL(8,2) NOT NULL,
  UNIQUE (source, destination)
);
CREATE TABLE buses (
  id INT AUTO_INCREMENT PRIMARY KEY,
  bus_name VARCHAR(80) NOT NULL,
  bus_number VARCHAR(20) NOT NULL UNIQUE,
  bus_type VARCHAR(40) NOT NULL,
  total_seats INT NOT NULL DEFAULT 40
);
CREATE TABLE schedules (
  id INT AUTO_INCREMENT PRIMARY KEY,
  bus_id INT NOT NULL,
  route_id INT NOT NULL,
  departure_time TIME NOT NULL,
  arrival_time TIME NOT NULL,
  FOREIGN KEY (bus_id) REFERENCES buses(id),
  FOREIGN KEY (route_id) REFERENCES routes(id)
);
CREATE TABLE bookings (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  schedule_id INT NOT NULL,
  journey_date DATE NOT NULL,
  total_fare DECIMAL(10,2) NOT NULL,
  status VARCHAR(12) NOT NULL DEFAULT 'CONFIRMED',
  booked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id),
  FOREIGN KEY (schedule_id) REFERENCES schedules(id)
);
CREATE TABLE booked_seats (
  id INT AUTO_INCREMENT PRIMARY KEY,
  booking_id INT NOT NULL,
  schedule_id INT NOT NULL,
  journey_date DATE NOT NULL,
  seat_no INT NOT NULL,
  passenger_name VARCHAR(80) NOT NULL,
  active TINYINT(1) NOT NULL DEFAULT 1,
  active_key INT GENERATED ALWAYS AS (IF(active=1, 1, NULL)) STORED,
  FOREIGN KEY (booking_id) REFERENCES bookings(id),
  -- prevents duplicate seat booking: only ONE active row per (schedule, date, seat)
  UNIQUE KEY uq_seat (schedule_id, journey_date, seat_no, active_key)
);
INSERT INTO routes (source,destination,distance_km,fare) VALUES
('Chennai','Madurai',460,650),('Madurai','Chennai',460,650),
('Chennai','Coimbatore',500,700),('Coimbatore','Chennai',500,700),
('Chennai','Bangalore',350,550),('Bangalore','Chennai',350,550),
('Chennai','Trichy',330,450),('Trichy','Chennai',330,450),
('Madurai','Coimbatore',210,380),('Coimbatore','Madurai',210,380);
INSERT INTO buses (bus_name,bus_number,bus_type,total_seats) VALUES
('Kallada Travels','TN01AB1001','AC Sleeper',40),
('SRS Express','TN02CD2002','AC Seater',40),
('Parveen Travels','TN03EF3003','Non-AC Seater',40),
('KPN Travels','TN04GH4004','Volvo Multi-Axle',40),
('Orange Tours','TN05JK5005','AC Sleeper',40);
INSERT INTO schedules (bus_id,route_id,departure_time,arrival_time) VALUES
(1,1,'21:00:00','05:00:00'),(2,1,'22:30:00','06:30:00'),(3,1,'06:00:00','14:00:00'),
(4,2,'21:30:00','05:30:00'),(5,2,'23:00:00','07:00:00'),
(2,3,'21:00:00','06:00:00'),(4,3,'22:00:00','07:00:00'),
(1,4,'20:30:00','05:30:00'),(5,5,'22:00:00','04:00:00'),(3,5,'07:00:00','13:00:00'),
(2,6,'21:00:00','03:00:00'),(4,7,'05:30:00','11:00:00'),(3,8,'15:00:00','20:30:00'),
(5,9,'08:00:00','12:00:00'),(1,10,'14:00:00','18:00:00');
