-- Fictional retailer "Northwind Outdoor". All people and data are made up.
CREATE TABLE customers (
    id    integer PRIMARY KEY,
    name  text NOT NULL,
    email text NOT NULL UNIQUE
);

CREATE TABLE orders (
    id          integer PRIMARY KEY,
    customer_id integer NOT NULL REFERENCES customers (id),
    item        text    NOT NULL,
    total_eur   numeric(10, 2) NOT NULL,
    status      text    NOT NULL
);

INSERT INTO customers VALUES
    (1, 'Amina Rossi', 'amina@example.com'),
    (2, 'Luca Bianchi', 'luca@example.com');

INSERT INTO orders VALUES
    (1001, 1, 'Trail tent', 249.00, 'shipped'),
    (1002, 1, 'Headlamp', 39.90, 'processing'),
    (2001, 2, 'Climbing rope', 179.50, 'shipped');

-- The agent only ever reads, and row-level security limits it to one customer per connection.
CREATE ROLE agent_reader LOGIN PASSWORD 'agent_reader';
GRANT SELECT ON customers, orders TO agent_reader;

ALTER TABLE customers ENABLE ROW LEVEL SECURITY;
ALTER TABLE orders ENABLE ROW LEVEL SECURITY;

CREATE POLICY own_profile ON customers FOR SELECT TO agent_reader
    USING (id = nullif(current_setting('app.customer_id', true), '')::integer);
CREATE POLICY own_orders ON orders FOR SELECT TO agent_reader
    USING (customer_id = nullif(current_setting('app.customer_id', true), '')::integer);
