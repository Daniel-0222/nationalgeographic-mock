import os
from flask import Flask, render_template, request, jsonify, redirect, url_for
from models import db, Article
from seed_data import seed_database

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///natgeo.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'natgeo-mock-secret'

db.init_app(app)

CATEGORIES = {
    'animals': {
        'name': 'Animals',
        'description': 'Step into the world of animals, from wildlife to beloved pets. Learn about some of nature\'s most incredible species through recent discoveries and groundbreaking studies on animal habitats, behaviors, and unique adaptations.'
    },
    'history': {
        'name': 'History & Culture',
        'description': 'Explore the stories of our past and the diverse cultures that shape our world. From ancient civilizations to modern movements, discover humanity\'s shared heritage.'
    },
    'travel': {
        'name': 'Travel',
        'description': 'Discover the world\'s most fascinating destinations. From remote wilderness to vibrant cities, find inspiration for your next adventure.'
    },
    'health': {
        'name': 'Health',
        'description': 'Stay informed about the latest health discoveries, wellness research, and medical breakthroughs that are changing how we live and age.'
    },
    'science': {
        'name': 'Science & Nature',
        'description': 'Uncover the mysteries of our natural world and beyond. From deep ocean trenches to distant galaxies, explore the frontiers of scientific discovery.'
    },
    'environment': {
        'name': 'Environment',
        'description': 'Understand the pressing environmental challenges of our time. From climate change to conservation efforts, learn about protecting our planet.'
    }
}

PER_PAGE = 16


@app.route('/')
def index():
    hero = Article.query.order_by(Article.published_date.desc()).first()
    articles = Article.query.order_by(Article.published_date.desc()).offset(1).limit(8).all()
    return render_template('index.html', hero=hero, articles=articles, categories=CATEGORIES)


@app.route('/<category>')
def category_page(category):
    if category not in CATEGORIES:
        return render_template('404.html'), 404
    page = request.args.get('page', 1, type=int)
    cat_info = CATEGORIES[category]
    pagination = Article.query.filter_by(category=category).order_by(
        Article.published_date.desc()
    ).paginate(page=page, per_page=PER_PAGE, error_out=False)
    return render_template('category.html', category=category, cat_info=cat_info,
                           articles=pagination.items, pagination=pagination, categories=CATEGORIES)


@app.route('/<category>/article/<slug>')
def article_detail(category, slug):
    article = Article.query.filter_by(category=category, slug=slug).first()
    if not article:
        # Auto-create fallback for unknown slugs
        article = Article.query.filter_by(category=category).order_by(
            Article.published_date.desc()).first()
        if not article:
            return render_template('404.html'), 404
    related = Article.query.filter_by(category=category).filter(
        Article.id != article.id
    ).order_by(Article.published_date.desc()).limit(4).all()
    return render_template('article.html', article=article, related=related, categories=CATEGORIES)


@app.route('/search')
def search():
    q = request.args.get('q', '').strip()
    category_filter = request.args.get('category', '')
    sort_by = request.args.get('sort', 'relevance')
    page = request.args.get('page', 1, type=int)

    query = Article.query
    if q:
        search_term = f'%{q}%'
        query = query.filter(
            db.or_(
                Article.title.ilike(search_term),
                Article.excerpt.ilike(search_term),
                Article.body.ilike(search_term)
            )
        )
    if category_filter:
        query = query.filter_by(category=category_filter)

    if sort_by == 'date':
        query = query.order_by(Article.published_date.desc())
    else:
        query = query.order_by(Article.published_date.desc())

    pagination = query.paginate(page=page, per_page=PER_PAGE, error_out=False)
    total = pagination.total

    return render_template('search.html', q=q, articles=pagination.items,
                           pagination=pagination, total=total,
                           category_filter=category_filter, sort_by=sort_by,
                           categories=CATEGORIES)


@app.route('/login')
def login_page():
    return render_template('login.html', categories=CATEGORIES)


@app.route('/login', methods=['POST'])
def login_submit():
    email = request.form.get('email', '')
    password = request.form.get('password', '')
    # Mock login - always succeed with any credentials
    return redirect(url_for('index'))


@app.route('/subscribe')
def subscribe():
    return render_template('subscribe.html', categories=CATEGORIES)


# Env support routes
@app.route('/env/reset', methods=['POST'])
def env_reset():
    db.drop_all()
    db.create_all()
    seed_database(db)
    return jsonify({'status': 'ok', 'message': 'Database reset and reseeded'})


@app.route('/env/state')
def env_state():
    articles = Article.query.all()
    return jsonify({
        'total_articles': len(articles),
        'categories': {cat: Article.query.filter_by(category=cat).count() for cat in CATEGORIES},
        'articles': [a.to_dict() for a in articles[:20]]
    })


@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html', categories=CATEGORIES), 404


with app.app_context():
    db.create_all()
    if Article.query.count() == 0:
        seed_database(db)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
