import requests
from bs4 import BeautifulSoup
from PIL import Image, ImageDraw
from io import BytesIO
from urllib.parse import urljoin
import json
import re
import hashlib


class LogoExtractor:
    
    def __init__(self, timeout=20):
        self.timeout = timeout
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
        }
        self.clearbit_api = "https://logo.clearbit.com/"
    
    def try_clearbit_api(self, domain):
        try:
            url = f"{self.clearbit_api}{domain}"
            response = requests.get(url, timeout=5, allow_redirects=True, verify=False)
            if response.status_code == 200 and len(response.content) > 1000:
                return url
        except:
            pass
        return None
    
    def try_google_favicon_service(self, domain):
        try:
            url = f"https://www.google.com/s2/favicons?domain={domain}&sz=128"
            return url
        except:
            pass
        return None
    
    def try_duckduckgo_icon(self, domain):
        try:
            url = f"https://icons.duckduckgo.com/ip3/{domain}.ico"
            return url
        except:
            pass
        return None
    
    def try_protocols(self, domain):
        for protocol in ['https', 'http']:
            url = f"{protocol}://{domain}"
            try:
                response = requests.get(url, headers=self.headers, timeout=self.timeout, 
                                       allow_redirects=True, verify=False)
                if response.status_code == 200:
                    return response, url
            except:
                continue
        return None, None
    
    def get_logo_urls(self, domain):
        logo_candidates = []
        
        clearbit_url = self.try_clearbit_api(domain)
        if clearbit_url:
            logo_candidates.append(('clearbit', clearbit_url))
        
        response, base_url = self.try_protocols(domain)
        
        if not response:
            google_url = self.try_google_favicon_service(domain)
            if google_url:
                logo_candidates.append(('google', google_url))
            
            ddg_url = self.try_duckduckgo_icon(domain)
            if ddg_url:
                logo_candidates.append(('duckduckgo', ddg_url))
            
            return logo_candidates
        
        soup = BeautifulSoup(response.content, 'html.parser')
        logo_candidates = []
        
        meta_tags = [
            ('meta', 'property', 'og:image'),
            ('meta', 'name', 'twitter:image'),
            ('meta', 'itemprop', 'logo'),
            ('meta', 'property', 'og:logo'),
        ]
        
        for tag, attr, value in meta_tags:
            elements = soup.find_all(tag, {attr: value})
            for el in elements:
                content = el.get('content', el.get('href', ''))
                if content:
                    logo_candidates.append(('meta', urljoin(base_url, content)))
        
        link_rels = ['apple-touch-icon', 'icon', 'shortcut icon', 'apple-touch-icon-precomposed', 
                     'mask-icon', 'fluid-icon']
        for rel in link_rels:
            links = soup.find_all('link', rel=lambda x: x and rel in str(x).lower())
            for link in links:
                href = link.get('href', '')
                if href:
                    logo_candidates.append(('icon', urljoin(base_url, href)))
        
        json_ld_scripts = soup.find_all('script', type='application/ld+json')
        for script in json_ld_scripts:
            try:
                data = json.loads(script.string)
                if isinstance(data, dict):
                    logo = data.get('logo', data.get('image', ''))
                    if isinstance(logo, str) and logo:
                        logo_candidates.append(('jsonld', urljoin(base_url, logo)))
                    elif isinstance(logo, dict) and logo.get('url'):
                        logo_candidates.append(('jsonld', urljoin(base_url, logo['url'])))
            except:
                pass
        
        logo_selectors = [
            'img[class*="logo" i]',
            'img[id*="logo" i]',
            'img[alt*="logo" i]',
            'img[src*="logo" i]',
            'a[class*="logo" i] img',
            'a[id*="logo" i] img',
            'div[class*="logo" i] img',
            'div[id*="logo" i] img',
            'header img[class*="brand" i]',
            'nav img[class*="brand" i]',
            '.navbar-brand img',
            '.site-logo img',
            '.site-branding img',
            '.brand img',
            '.logo img',
            '#logo img',
            '[class*="header"] img[alt*="logo" i]',
            '[class*="navbar"] img[alt*="logo" i]',
            'svg[class*="logo" i]',
            'svg[id*="logo" i]',
        ]
        
        for selector in logo_selectors:
            try:
                elements = soup.select(selector)
                for el in elements:
                    if el.name == 'svg':
                        logo_candidates.append(('svg_inline', el))
                    else:
                        src = el.get('src', el.get('data-src', el.get('data-lazy-src', '')))
                        if src and 'data:image' not in src and not src.lower().endswith('.svg'):
                            logo_candidates.append(('css', urljoin(base_url, src)))
            except:
                pass
        
        header = soup.find('header')
        if header:
            imgs = header.find_all('img', limit=10)
            for img in imgs:
                src = img.get('src', img.get('data-src', img.get('data-lazy-src', '')))
                if src and 'data:image' not in src:
                    logo_candidates.append(('header', urljoin(base_url, src)))
        
        nav = soup.find('nav')
        if nav:
            imgs = nav.find_all('img', limit=5)
            for img in imgs:
                src = img.get('src', img.get('data-src', img.get('data-lazy-src', '')))
                if src and 'data:image' not in src:
                    logo_candidates.append(('nav', urljoin(base_url, src)))
        
        common_paths = [
            '/logo.png', '/logo.jpg', '/logo.jpeg', '/logo.gif', '/logo.webp',
            '/images/logo.png', '/images/logo.jpg', 
            '/assets/logo.png', '/assets/images/logo.png',
            '/img/logo.png', '/img/logo.jpg', '/static/logo.png',
            '/media/logo.png', '/wp-content/uploads/logo.png',
            '/content/logo.png', '/site/logo.png'
        ]
        for path in common_paths:
            logo_candidates.append(('direct', urljoin(base_url, path)))
        
        favicon_paths = [
            '/favicon.ico', '/favicon.png', '/favicon.jpg',
            '/apple-touch-icon.png', '/apple-touch-icon-precomposed.png',
            '/android-chrome-192x192.png', '/android-chrome-512x512.png'
        ]
        for path in favicon_paths:
            logo_candidates.append(('favicon', urljoin(base_url, path)))
        
        google_url = self.try_google_favicon_service(domain)
        if google_url:
            logo_candidates.append(('google', google_url))
        
        ddg_url = self.try_duckduckgo_icon(domain)
        if ddg_url:
            logo_candidates.append(('duckduckgo', ddg_url))
        
        return logo_candidates
    
    def extract_svg_metadata(self, svg_element):
        try:
            svg_str = str(svg_element)
            
            colors = []
            color_patterns = [
                r'fill=["\']?(#[0-9a-fA-F]{6}|#[0-9a-fA-F]{3}|rgb\([^)]+\))',
                r'stroke=["\']?(#[0-9a-fA-F]{6}|#[0-9a-fA-F]{3})',
                r'color:[^;]*(#[0-9a-fA-F]{6}|#[0-9a-fA-F]{3})'
            ]
            
            for pattern in color_patterns:
                colors.extend(re.findall(pattern, svg_str, re.IGNORECASE))
            
            svg_hash = hashlib.md5((svg_str + ''.join(colors)).encode()).hexdigest()[:16]
            
            img = Image.new('RGB', (128, 128), color='white')
            if colors:
                draw = ImageDraw.Draw(img)
                block_size = 128 // max(len(colors), 1)
                for i, color in enumerate(colors[:8]):
                    try:
                        if color.startswith('#'):
                            draw.rectangle([0, i*block_size, 128, (i+1)*block_size], fill=color)
                    except:
                        pass
            
            return img
        except:
            return None
    
    def download_and_convert(self, logo_url, strategy_type=None, svg_element=None):
        try:
            if strategy_type == 'svg_inline' and svg_element:
                return self.extract_svg_metadata(svg_element)
            
            if logo_url.lower().endswith('.svg'):
                return None
            
            response = requests.get(logo_url, headers=self.headers, timeout=15, verify=False)
            response.raise_for_status()
            
            content_type = response.headers.get('content-type', '')
            if 'svg' in content_type.lower():
                return None
            
            if len(response.content) < 100:
                return None
            
            img = Image.open(BytesIO(response.content))
            
            if img.mode in ('RGBA', 'LA', 'P'):
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P':
                    img = img.convert('RGBA')
                background.paste(img, mask=img.split()[-1] if img.mode in ('RGBA', 'LA') else None)
                img = background
            elif img.mode != 'RGB':
                img = img.convert('RGB')
            
            if img.width < 10 or img.height < 10:
                return None
            
            if img.width < 32 and img.height < 32:
                scale_factor = 32 // min(img.width, img.height)
                img = img.resize((img.width * scale_factor, img.height * scale_factor), Image.LANCZOS)
            
            return img
        except Exception as e:
            return None
    
    def extract_logo(self, domain):
        logo_candidates = self.get_logo_urls(domain)
        
        for strategy, logo_url_or_element in logo_candidates:
            try:
                if strategy == 'svg_inline':
                    img = self.download_and_convert(None, strategy, logo_url_or_element)
                else:
                    img = self.download_and_convert(logo_url_or_element, strategy)
                
                if img and img.width >= 16 and img.height >= 16:
                    return img, logo_url_or_element if isinstance(logo_url_or_element, str) else 'inline_svg'
            except:
                continue
        
        return None, None