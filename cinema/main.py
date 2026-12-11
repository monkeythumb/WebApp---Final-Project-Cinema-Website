import datetime
from decimal import Decimal

from flask import Blueprint, render_template, redirect, url_for, flash, abort, request, Response
import flask_login

from . import db, model
from .booking_food import food_choices, read_food_form
from .permissions import is_staff, require_staff, require_customer

bp = Blueprint("main", __name__)
booking_bp = Blueprint("bookings", __name__, url_prefix="/bookings")


def upcoming_showtime_bounds():
    now = datetime.datetime.now()
    end = datetime.datetime.combine(now.date(), datetime.time.min) + datetime.timedelta(days=7)
    return now, end


def upcoming_showtimes(movie_id=None):
    now, end = upcoming_showtime_bounds()
    query = db.select(model.Showtime).where(
        model.Showtime.starts_at >= now,
        model.Showtime.starts_at < end,
    )
    if movie_id is not None:
        query = query.where(model.Showtime.movie_id == movie_id)
    return db.session.execute(query.order_by(model.Showtime.starts_at)).scalars().all()

def showtime_is_bookable(showtime):
    now, end = upcoming_showtime_bounds()
    starts_at = showtime.starts_at.replace(tzinfo=None)
    return now <= starts_at < end

def ticket_price_for(showtime):
    # The ticket price depends on the day of the week of the showtime
    query = db.select(model.TicketPrice.price).where(
        model.TicketPrice.weekday == showtime.starts_at.weekday()
    )
    return db.session.execute(query).scalar_one_or_none()

def render_booking_form(showtime, form=None, error=None, status=200):
    food_items, packages = food_choices()
    seats_remaining = showtime.screen.capacity - sum(
        booking.seats for booking in showtime.bookings
    )
    return (
        render_template(
            "main/book.html",
            showtime=showtime,
            food_items=food_items,
            packages=packages,
            seats_remaining=seats_remaining,
            ticket_price=ticket_price_for(showtime),
            form=form or {},
            error=error,
        ),
        status,
        
    )


# controller
@bp.route("/")                                                            # connects the url to this function GET only
@bp.route("/day/<int:offset>")                                            # /day/1 = tomorrow, /day/2 = the day after
@flask_login.login_required                                               # if not logged in, send them to the login page instead of running the function
def index(offset=0):                                                      # the controller with no paramaters bc the URL has no variable part
    if offset < 0 or offset > 6:
        abort(404)

    day = datetime.date.today() + datetime.timedelta(days=offset)         # the date we are showing
    day_start = datetime.datetime.combine(day, datetime.time.min)      # that day at 00:00
    day_end = day_start + datetime.timedelta(days=1)                   # the next day at 00:00
    if offset == 0:
        day_start = datetime.datetime.now()         # today: hide showtimes that already started

    query = (
        db.select(model.Showtime).where(model.Showtime.starts_at >= day_start).where(model.Showtime.starts_at < day_end).order_by(model.Showtime.starts_at) # earliest first 
    )
    showtimes = db.session.execute(query).scalars().all()
    showtimes_by_movie = {}
    for showtime in showtimes:
        if showtime.movie not in showtimes_by_movie:
            showtimes_by_movie[showtime.movie] = []
        showtimes_by_movie[showtime.movie].append(showtime)
    return render_template("main/index.html", day=day, offset=offset, showtimes_by_movie=showtimes_by_movie)


# show upcoming movies, loading showtimes filter by showtimes 


@bp.route("/movie/<int:movie_id>")                                        # function handles /movie/< # >
@flask_login.login_required                                               # only logged in users
def movie(movie_id):                                                      # function with parameter of the movie id
    movie = db.get_or_404(model.Movie, movie_id)                          # store in "movie" the Movie with that id or 404 error
    return render_template(
        "main/movie.html", movie=movie, showtimes=upcoming_showtimes(movie.id)
    )

@bp.route("/movie/<int:movie_id>/poster")
@flask_login.login_required
def movie_poster(movie_id):
    movie = db.get_or_404(model.Movie, movie_id)
    if movie.poster_data is None:
        abort(404)
    return Response(movie.poster_data, mimetype=movie.poster_mime_type)   # builds an HTTP response whose body is the raw image bytes, with ContentType
                                                                          # header taken from the saved MIME type, so browser knows its an image


@bp.route("/bookings")
@flask_login.login_required
def bookings():
    query = (
        db.select(model.Booking)
        .join(model.Booking.showtime)
        .where(model.Booking.user == flask_login.current_user)
        .order_by(model.Showtime.starts_at)
    )
    my_bookings = db.session.execute(query).scalars().all()
    now = datetime.datetime.now()
    upcoming = [b for b in my_bookings if b.showtime.starts_at >= now]
    past = [b for b in my_bookings if b.showtime.starts_at < now]
    return render_template("main/bookings.html", upcoming=upcoming, past=past)


@booking_bp.route("/<int:showtime_id>/book", methods=["GET", "POST"])
@flask_login.login_required
def book(showtime_id):
    require_customer()
    showtime = db.get_or_404(model.Showtime, showtime_id)
    if not showtime_is_bookable(showtime):
        flash("This showtime is no longer available for booking.")
        return redirect(url_for("main.movie", movie_id=showtime.movie_id))

    if request.method == "GET":
        return render_booking_form(showtime)

    try:
        seats = int(request.form.get("seats", ""))
    except (TypeError, ValueError):
        return render_booking_form(showtime, request.form, "Enter a valid number of seats.", 400)

    seats_remaining = showtime.screen.capacity - sum(
        booking.seats for booking in showtime.bookings
    )
    if seats < 1:
        return render_booking_form(showtime, request.form, "Choose at least one seat.", 400)
    if seats > seats_remaining:
        return render_booking_form(
            showtime,
            request.form,
            "There are only {} seats remaining.".format(max(seats_remaining, 0)),
            400,
        )

    food_quantities, package_quantities, error = read_food_form(request.form, seats)
    if error:
        return render_booking_form(showtime, request.form, error, 400)

    ticket_price = db.session.execute(
        db.select(model.TicketPrice.price).where(
            model.TicketPrice.weekday == showtime.starts_at.weekday()
        )
    ).scalar_one_or_none()
    if ticket_price is None:
        return render_booking_form(
            showtime, request.form, "Ticket pricing is not configured for this day.", 400
        )

    food_items, packages = food_choices()
    food_by_id = {item.id: item for item in food_items}
    package_by_id = {package.id: package for package in packages}
    free_tickets = sum(
        package_by_id[package_id].ticket_included * quantity
        for package_id, quantity in package_quantities.items()
    )

    total_price = Decimal(seats - free_tickets) * ticket_price
    total_price += sum(
        (food_by_id[item_id].price * quantity for item_id, quantity in food_quantities.items()),
        Decimal("0.00"),
    )
    total_price += sum(
        (
            package_by_id[package_id].price * quantity
            for package_id, quantity in package_quantities.items()
        ),
        Decimal("0.00"),
    )

    booking = model.Booking(
        user=flask_login.current_user,
        showtime=showtime,
        seats=seats,
        ticket_price=ticket_price,
        free_tickets=free_tickets,
        total_price=total_price,
    )
    for item_id, quantity in food_quantities.items():
        item = food_by_id[item_id]
        booking.foods.append(
            model.BookingFood(food_item=item, quantity=quantity, unit_price=item.price)
        )
    for package_id, quantity in package_quantities.items():
        package = package_by_id[package_id]
        booking.packages.append(
            model.BookingPackage(package=package, quantity=quantity, unit_price=package.price)
        )

    db.session.add(booking)
    db.session.commit()
    flash("Your booking has been confirmed. Total: {:.2f} €".format(total_price))
    return redirect(url_for("main.bookings"))


@bp.route("/staff/movies/new")
@flask_login.login_required
def new_movie():
    require_staff()
    return render_template("main/new_movie.html")

# AI API Poster help
@bp.route("/staff/movies/new", methods=["POST"])
@flask_login.login_required
def new_movie_post():
    require_staff()

    # numbers come from the form as txt so convertthem and reject bad input
    try:
        duration = int(request.form.get("duration_minutes"))
        year = int(request.form.get("release_year"))
    except (TypeError, ValueError):
        flash("Duration and release year must be whole numbers") 
        return redirect(url_for("main.new_movie"))

    poster_data = None
    poster_mime_type = None  # LargeBinary
    poster = request.files.get("poster")                    # gets uploaded file from the form. text->request.form, files->requests.files
    if poster and poster.filename:                          # no poster if poster.filename is empty
        if not poster.mimetype.startswith("image/"):        # mimetype=file's type as browser reports it
            flash("The poster must be an image file.")      
            return redirect(url_for("main.new_movie"))
        poster_data = poster.read()                         # reads file's contents as bytes which gets saved in poster_data
        if len(poster_data) > model.Movie.MAX_POSTER_SIZE:
            flash("The poster is too big (maximum 1 MB)")
            return redirect(url_for("main.new_movie"))
        poster_mime_type = poster.mimetype

    movie = model.Movie(
        title=request.form.get("title"),
        synopsis=request.form.get("synopsis"),
        duration_minutes=duration,
        age_rating=request.form.get("age_rating"),
        genre=request.form.get("genre"),
        director=request.form.get("director"),
        actors=request.form.get("actors", ""),
        release_year=year,
        poster_data=poster_data,
        poster_mime_type=poster_mime_type,
    )

    db.session.add(movie)
    db.session.commit()
    flash("Movie added!")
    return redirect(url_for("main.movie", movie_id=movie.id))