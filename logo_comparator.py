import numpy as np
import imagehash


class LogoComparator:
    
    def __init__(self):
        pass
    
    def compute_phash(self, img, hash_size=8):
        return imagehash.phash(img, hash_size=hash_size)
    
    def compute_dhash(self, img, hash_size=8):
        return imagehash.dhash(img, hash_size=hash_size)
    
    def compute_average_hash(self, img, hash_size=8):
        return imagehash.average_hash(img, hash_size=hash_size)
    
    def compute_whash(self, img, hash_size=8):
        return imagehash.whash(img, hash_size=hash_size)
    
    def compute_color_histogram(self, img, bins=32):
        img_array = np.array(img.resize((256, 256)))
        hist = []
        for i in range(3):
            channel_hist, _ = np.histogram(img_array[:,:,i], bins=bins, range=(0, 256))
            hist.extend(channel_hist / (256 * 256))
        return np.array(hist)
    
    def histogram_similarity(self, hist1, hist2):
        correlation = np.corrcoef(hist1, hist2)[0, 1]
        return max(0, correlation)
    
    def compute_features(self, img):
        features = {
            'phash': self.compute_phash(img),
            'dhash': self.compute_dhash(img),
            'avg_hash': self.compute_average_hash(img),
            'whash': self.compute_whash(img),
            'color_hist': self.compute_color_histogram(img),
            'aspect_ratio': img.width / img.height if img.height > 0 else 1.0,
            'size': (img.width, img.height)
        }
        return features
    
    def compare_logos(self, features1, features2):
        scores = []
        
        phash_diff = features1['phash'] - features2['phash']
        phash_sim = 1 - (phash_diff / 64.0)
        scores.append(phash_sim * 0.30)
        
        dhash_diff = features1['dhash'] - features2['dhash']
        dhash_sim = 1 - (dhash_diff / 64.0)
        scores.append(dhash_sim * 0.25)
        
        avghash_diff = features1['avg_hash'] - features2['avg_hash']
        avghash_sim = 1 - (avghash_diff / 64.0)
        scores.append(avghash_sim * 0.15)
        
        whash_diff = features1['whash'] - features2['whash']
        whash_sim = 1 - (whash_diff / 64.0)
        scores.append(whash_sim * 0.10)
        
        hist_sim = self.histogram_similarity(features1['color_hist'], features2['color_hist'])
        scores.append(hist_sim * 0.15)
        
        ar1, ar2 = features1['aspect_ratio'], features2['aspect_ratio']
        ar_diff = abs(ar1 - ar2) / max(ar1, ar2)
        ar_sim = 1 - min(ar_diff, 1.0)
        scores.append(ar_sim * 0.05)
        
        return sum(scores)