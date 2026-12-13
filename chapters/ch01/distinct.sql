SELECT SUM(m) FROM (SELECT DISTINCT side,m,bp FROM tape WHERE side='loan');
SELECT SUM(m) FROM (SELECT DISTINCT ticket,side,m,bp FROM tape WHERE side='loan');
