import warnings
import urllib3
import pandas as pd

from logo_clustering_system import LogoClusteringSystem


def main():
    warnings.filterwarnings('ignore')
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    df = pd.read_parquet("logos.snappy.parquet")
    domains = df['domain'].tolist()
    
    print(f"Loaded {len(domains)} domains")
    print("Using Union-Find algorithm\n")
    
    system = LogoClusteringSystem(similarity_threshold=0.85)
    
    results = system.extract_all_logos(domains[:5000], max_workers=25)
    
    groups = system.group_similar_logos()
    
    system.save_results(groups)
    
    print("\n=== Sample Groups ===")
    for i, group in enumerate(groups[:10]):
        print(f"\nGroup {i+1} ({len(group)} domains):")
        for domain in group[:5]:
            print(f"  - {domain}")
        if len(group) > 5:
            print(f"  ... and {len(group) - 5} more")


if __name__ == "__main__":
    main()