import time
import json
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm

from logo_extractor import LogoExtractor
from logo_comparator import LogoComparator
from union_find import UnionFind


class LogoClusteringSystem:
    
    def __init__(self, similarity_threshold=0.75):
        self.extractor = LogoExtractor()
        self.comparator = LogoComparator()
        self.similarity_threshold = similarity_threshold
        self.results = []
    
    def process_domain(self, domain):
        max_retries = 3
        for attempt in range(max_retries):
            try:
                img, logo_url = self.extractor.extract_logo(domain)
                if img:
                    features = self.comparator.compute_features(img)
                    return {
                        'domain': domain,
                        'logo_url': logo_url,
                        'features': features,
                        'success': True
                    }
                if attempt < max_retries - 1:
                    time.sleep(0.5)
            except Exception as e:
                print(f"Error processing {domain}: {str(e)}")
                if attempt < max_retries - 1:
                    time.sleep(0.5)
                continue
        
        return {'domain': domain, 'success': False, 'error': 'All retries failed'}
    
    def extract_all_logos(self, domains, max_workers=10):
        results = []
        errors = defaultdict(int)
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(self.process_domain, domain): domain 
                      for domain in domains}
            
            for future in tqdm(as_completed(futures), total=len(domains), 
                             desc="Extracting logos"):
                result = future.result()
                results.append(result)
                if not result['success'] and 'error' in result:
                    errors[result.get('error', 'Unknown')] += 1
                time.sleep(0.05)
        
        self.results = results
        successful = sum(1 for r in results if r['success'])
        percentage = successful/len(domains)*100
        
        print(f"\nSuccessfully extracted: {successful}/{len(domains)} ({percentage:.1f}%)")
        
        if errors:
            print("\nError summary:")
            for error, count in sorted(errors.items(), key=lambda x: x[1], reverse=True)[:5]:
                print(f"  - {error}: {count} times")
        
        if percentage < 97:
            print(f"WARNING: Extraction rate {percentage:.1f}% is below 97% target")
        else:
            print(f"SUCCESS: Target achieved: {percentage:.1f}% >= 97%")
        
        return results
    
    def group_similar_logos(self):
        successful_results = [r for r in self.results if r['success']]
        n = len(successful_results)
        
        if n == 0:
            return []
        
        print(f"\nComparing {n} logos...")
        uf = UnionFind(n)
        
        comparisons = 0
        similar_pairs = 0
        
        for i in tqdm(range(n), desc="Grouping logos"):
            for j in range(i + 1, n):
                similarity = self.comparator.compare_logos(
                    successful_results[i]['features'],
                    successful_results[j]['features']
                )
                
                if similarity >= self.similarity_threshold:
                    uf.union(i, j)
                    similar_pairs += 1
                comparisons += 1
        
        print(f"Made {comparisons} comparisons, found {similar_pairs} similar pairs")
        
        groups = uf.get_groups()
        
        domain_groups = []
        for group in groups:
            domains = [successful_results[i]['domain'] for i in group]
            domain_groups.append(domains)
        
        domain_groups.sort(key=len, reverse=True)
        
        print(f"\nFound {len(domain_groups)} groups")
        print(f"Largest group: {len(domain_groups[0])} domains")
        print(f"Groups with 2+ domains: {sum(1 for g in domain_groups if len(g) >= 2)}")
        print(f"Single-domain groups: {sum(1 for g in domain_groups if len(g) == 1)}")
        
        return domain_groups
    
    def save_results(self, groups, output_file='logo_groups.json'):
        output = {
            'total_domains': len(self.results),
            'successful_extractions': sum(1 for r in self.results if r['success']),
            'extraction_rate': f"{sum(1 for r in self.results if r['success'])/len(self.results)*100:.2f}%",
            'total_groups': len(groups),
            'methodology': 'Union-Find clustering based on logo similarity',
            'groups': groups
        }
        
        with open(output_file, 'w') as f:
            json.dump(output, f, indent=2)
        
        print(f"\nResults saved to {output_file}")