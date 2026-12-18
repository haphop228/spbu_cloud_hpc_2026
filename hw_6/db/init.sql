CREATE ROLE cloudcalc LOGIN;
GRANT CONNECT ON DATABASE cloudcalc TO cloudcalc;
GRANT USAGE, CREATE ON SCHEMA public TO cloudcalc;
