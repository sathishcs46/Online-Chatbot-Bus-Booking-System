USE busbot;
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
