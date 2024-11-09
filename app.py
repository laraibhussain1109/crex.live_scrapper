from flask import Flask, render_template, jsonify
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from flask_caching import Cache

app = Flask(__name__)

# Configure cache
cache = Cache(app, config={'CACHE_TYPE': 'SimpleCache', 'CACHE_DEFAULT_TIMEOUT': 10})

url = 'https://crex.live/fixtures/match-list'
base_url = 'https://crex.live'
css_selectors = {
    'match': 'li.match-card-container',
    'team1': 'span.team-name',
    'team2': 'span.team-name',
    'score1': 'span.team-score',
    'score2': 'span.team-score',
    'date': 'div.result',
    'link': 'a'
}

def get_match_links(url, css_selectors, base_url):
    """
    Scrapes main page to retrieve basic match info and relative links.
    """
    response = requests.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')
    matches = []
    match_elements = soup.select(css_selectors['match'])

    for match in match_elements:
        team_names = match.select(css_selectors['team1'])
        scores = match.select(css_selectors['score1'])
        team1 = team_names[0].get_text(strip=True) if len(team_names) > 0 else 'N/A'
        team2 = team_names[1].get_text(strip=True) if len(team_names) > 1 else 'N/A'
        score1 = scores[0].get_text(strip=True) if len(scores) > 0 else 'N/A'
        score2 = scores[1].get_text(strip=True) if len(scores) > 1 else 'N/A'
        date = match.select_one(css_selectors['date']).get_text(strip=True) if match.select_one(css_selectors['date']) else 'N/A'
        link_tag = match.select_one(css_selectors['link'])
        relative_link = link_tag['href'] if link_tag and 'href' in link_tag.attrs else 'N/A'
        
        
        match_details = {
            'team1': team1,
            'team2': team2,
            'score1': score1,
            'score2': score2,
            'date': date,
            'link': relative_link  
        }
        matches.append(match_details)
    return matches

@cache.cached(timeout=10, key_prefix='match_links')
def get_cached_match_links():
    """Cached function to retrieve match links."""
    return get_match_links(url, css_selectors, base_url)

def get_match_details(match_url):
    full_url = urljoin(base_url, match_url)
    response = requests.get(full_url)
    soup = BeautifulSoup(response.text, 'html.parser')
    scores = {}
    squads = {}
    score_sections = soup.select('div.d-flex.container')
    squad_sections = soup.select('div.live-data')

    for score_section in score_sections:
        team_name = score_section.select_one('div.team-name.team-1').get_text(strip=True) if score_section.select_one('div.team-name.team-1') else 'N/A'
        team_score = score_section.select_one('div.team-score').get_text(strip=True) if score_section.select_one('div.team-score') else 'N/A'
        if team_name != 'N/A':
            scores[team_name] = team_score
    for squad_section in squad_sections:
        team_name = squad_section.select_one('div.batsmen-info-wrapper').get_text(strip=True) if squad_section.select_one('div.batsmen-info-wrapper') else 'N/A'
        players = [player.get_text(strip=True) for player in squad_section.select('div.batsmen-name')]
        if team_name != 'N/A':
            squads[team_name] = players
    return {'scores': scores, 'squads': squads}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/matches-data')
def matches_data():
    """Fetch and return cached match data in JSON format."""
    matches = get_cached_match_links()
    return jsonify(matches)

@app.route('/match/<path:match_url>')
def match_detail(match_url):
    return render_template('match_detail.html')

@app.route('/match/<path:match_url>-data')
@cache.cached(timeout=10)
def match_detail_data(match_url):
    """Fetch match details and cache them to reduce load time."""
    detailed_info = get_match_details(match_url)
    return jsonify(detailed_info)

if __name__ == '__main__':
    app.run(debug=True)
