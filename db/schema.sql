CREATE TABLE IF NOT EXISTS birthdays (
  user_id INT UNIQUE,
  name TEXT,
  day INT NOT NULL,
  month INT NOT NULL,
  year INT
);
