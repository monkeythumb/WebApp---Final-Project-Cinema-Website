# 🍿 Best Movie Theater Ever

Web Applications (2026/27) final project, Universidad Carlos III de Madrid.
A Flask web application for a movie theater: customers browse showtimes and book seats, food and packages; management staff manage movies, showtimes, food and packages.

---

## 1. Authors

|---|---|
| Emily Stringfellow | `100615268` |
| Keerthanyaa Arun | `100614302` |

<!-- TODO: if the team has a third member, add them here. -->

---

## 2. Contributions of each team member

### Emily Stringfellow
- Initial project structure from the lab code, and user management (sign-up, login, logout, access control) adapted from Lab 4.
- Data model (`model.py`): users and roles, movies, screens, showtimes, ticket prices, food items, packages, bookings and booking lines.
- Checkpoint 1 preliminary views (templates and CSS).
- Shared access-control helpers (`permissions.py`: `require_staff`, `require_customer`), CSRF protection and the blueprint structure.
- Seed script (`seed.py`) that creates the tables, screens, ticket prices, two example movies and a management staff account.
- Movies: adding movies with a poster image upload, storing the poster in the database and displaying it.
- Package management (create, edit and remove packages of food and tickets).
- Booking improvements: only customers can book, and the ticket price and total are shown.
- Home page that shows the showings day by day (today, tomorrow and the following days).
- Visual theme (dark cinema style) and testing on the lab infrastructure (MariaDB database).

### Keerthanyaa Arun
- Food and beverage management (create, edit and remove food items).
- Showtime management (create, edit and remove showtimes), including a check that showtimes don't overlap on the same screen.
- Booking flow: choosing the number of seats, price by day of the week, screen capacity check, adding food items and packages, and limiting package tickets to the number of seats.
- Upcoming showtimes on the movie pages and the "My bookings" page.
- Password hashing method, styles for the staff pages, and the layout of the checkout and package forms.

---

## 3. Additional functionality to be evaluated

- **Editing and removing showtimes** (only adding them is mandatory).
- **Showtime overlap check:** staff can't schedule two showtimes in the same screen at overlapping times; the error message names the conflicting showtime.
- **Day-by-day browsing:** the home page shows today's showings, with arrows to move to the following days (up to 6 days ahead).
- **Seats remaining** shown on the booking page, and bookings refused when the screen is full.
- **Movie posters** shown on the home page and the movie pages.
- **Visual theme:** custom dark cinema design with a consistent colour scheme.

---

## 4. How to test the application

### Running it
1. Create and activate a virtual environment, then install the requirements:
   ```
   python3 -m venv venv
   . venv/bin/activate
   pip install -r requirements.txt
   ```
2. Create a `.env` file in the project folder (see `.env.example`):
   ```
   SECRET_KEY=<any random text>
   SQLALCHEMY_DATABASE_URI=mysql+pymysql://<user>:<password>@mysql.lab.it.uc3m.es/<database>
   ```
3. On an empty database, create the tables and starting data (screens, ticket prices and two  example movies). It also offers to create a management staff account. Then log in as staff to add showtimes, food items and packages before testing bookings:
   ```
   python3 seed.py
   ```
4. Run the application and open http://127.0.0.1:5000:
   ```
   flask --app=cinema run
   ```

### Test accounts

|---|---|
| Role | Email | Password |
| Management staff | `staff@cinema.com` | `staff1` |
| Customer | 'customer@cinema.com' | `customer1` |


### Notes
- Management staff accounts can't be created from the web application; they are inserted into the database with `seed.py`, as the project statement allows.
- The ticket prices for each day of the week are stored in the `ticket_prices` table (created by `seed.py`).

---

## 5. Use of generative artificial intelligence
Claude (Anthropic) was used to divide up the work between two teammates, explaining error messages, gave ideas on how to elevate our project (ie. with 
the color and the layout), finding bugs that we couldn't find, explained code from the labs to use on this project, suggested the seed.py and explained why 
it was a good idea and helped us create it, created the outline for this README.md
Copilot was used to debug errors.

**Parts of the code where we got AI help:**
- Receiving the uploaded poster image (`request.files`, checking its type and size) and serving it from the database (`Response` with its MIME type), in `main.py`.
- The seed script (`seed.py`).
- The day-by-day home page (`index` controller and `index.html`).
- CSS for the visual theme (`style.css`).

All the code included in the submission was reviewed, understood and rewritten by the team members.
