#!/usr/bin/env python3
"""
GitHub API Rate Limit Testing Script
Tests different request patterns to analyze rate limiting behavior
"""

import requests
import time
import json
from datetime import datetime
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

class GitHubAPITester:
    def __init__(self, base_url="https://api.github.com/users/octocat"):
        self.base_url = base_url
        self.results = []
        
    def make_request(self, request_id, delay_before=0):
        """Make a single API request and record metrics"""
        if delay_before > 0:
            time.sleep(delay_before)
            
        start_time = time.time()
        timestamp = datetime.now().isoformat()
        
        try:
            response = requests.get(self.base_url)
            end_time = time.time()
            response_time = (end_time - start_time) * 1000  # Convert to milliseconds
            
            # Extract rate limit headers
            rate_limit_remaining = response.headers.get('X-RateLimit-Remaining', 'N/A')
            rate_limit_limit = response.headers.get('X-RateLimit-Limit', 'N/A')
            rate_limit_reset = response.headers.get('X-RateLimit-Reset', 'N/A')
            
            result = {
                'request_id': request_id,
                'timestamp': timestamp,
                'status_code': response.status_code,
                'response_time_ms': response_time,
                'rate_limit_remaining': rate_limit_remaining,
                'rate_limit_limit': rate_limit_limit,
                'rate_limit_reset': rate_limit_reset,
                'success': response.status_code == 200
            }
            
            self.results.append(result)
            
            print(f"Request {request_id}: Status {response.status_code}, Time: {response_time:.2f}ms, Remaining: {rate_limit_remaining}")
            
            return result
            
        except requests.exceptions.RequestException as e:
            print(f"Request {request_id} failed: {e}")
            return None
    
    def test_burst_pattern(self, num_requests=10):
        """Test burst pattern - rapid consecutive requests"""
        print(f"\n=== Testing BURST Pattern ({num_requests} requests) ===")
        for i in range(num_requests):
            self.make_request(f"burst_{i}")
    
    def test_sustained_pattern(self, num_requests=10, delay_seconds=1):
        """Test sustained pattern - requests with delays"""
        print(f"\n=== Testing SUSTAINED Pattern ({num_requests} requests, {delay_seconds}s delay) ===")
        for i in range(num_requests):
            self.make_request(f"sustained_{i}", delay_seconds)
    
    def test_varied_delays(self, delays=[0.1, 0.5, 1, 2, 5]):
        """Test requests with varied delay patterns"""
        print(f"\n=== Testing VARIED DELAYS Pattern ===")
        for i, delay in enumerate(delays):
            self.make_request(f"varied_{i}", delay)
    
    def save_results(self, filename="api_test_results.json"):
        """Save results to JSON file"""
        with open(filename, 'w') as f:
            json.dump(self.results, f, indent=2)
        print(f"\nResults saved to {filename}")
    
    def analyze_results(self):
        """Analyze and display results"""
        if not self.results:
            print("No results to analyze")
            return
            
        df = pd.DataFrame(self.results)
        
        print("\n=== ANALYSIS RESULTS ===")
        print(f"Total requests: {len(df)}")
        print(f"Successful requests (200): {len(df[df['success'] == True])}")
        print(f"Failed requests: {len(df[df['success'] == False])}")
        
        if len(df[df['success'] == True]) > 0:
            print(f"\nResponse Time Statistics (ms):")
            print(f"  Min: {df['response_time_ms'].min():.2f}")
            print(f"  Max: {df['response_time_ms'].max():.2f}")
            print(f"  Mean: {df['response_time_ms'].mean():.2f}")
            print(f"  Std Dev: {df['response_time_ms'].std():.2f}")
        
        # Rate limit analysis
        rate_limits = [r for r in df['rate_limit_remaining'] if r != 'N/A']
        if rate_limits:
            print(f"\nRate Limit Analysis:")
            print(f"  Initial remaining: {rate_limits[0]}")
            print(f"  Final remaining: {rate_limits[-1]}")
            print(f"  Total used: {int(rate_limits[0]) - int(rate_limits[-1])}")
        
        return df
    
    def create_visualizations(self, df):
        """Create visualizations of the test results"""
        plt.style.use('seaborn-v0_8')
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 10))
        
        # Plot 1: Response times over requests
        ax1.plot(range(len(df)), df['response_time_ms'], 'b-o', alpha=0.7)
        ax1.set_title('Response Times Over Requests')
        ax1.set_xlabel('Request Number')
        ax1.set_ylabel('Response Time (ms)')
        ax1.grid(True, alpha=0.3)
        
        # Plot 2: Status codes distribution
        status_counts = df['status_code'].value_counts()
        ax2.bar(status_counts.index.astype(str), status_counts.values, color=['green' if x == 200 else 'red' for x in status_counts.index])
        ax2.set_title('Status Code Distribution')
        ax2.set_xlabel('Status Code')
        ax2.set_ylabel('Count')
        
        # Plot 3: Rate limit remaining over time
        rate_limits = [int(r) if r != 'N/A' else 0 for r in df['rate_limit_remaining']]
        ax3.plot(range(len(df)), rate_limits, 'g-o', alpha=0.7)
        ax3.set_title('Rate Limit Remaining Over Requests')
        ax3.set_xlabel('Request Number')
        ax3.set_ylabel('Rate Limit Remaining')
        ax3.grid(True, alpha=0.3)
        
        # Plot 4: Response time histogram
        ax4.hist(df['response_time_ms'], bins=20, alpha=0.7, color='orange', edgecolor='black')
        ax4.set_title('Response Time Distribution')
        ax4.set_xlabel('Response Time (ms)')
        ax4.set_ylabel('Frequency')
        
        plt.tight_layout()
        plt.savefig('api_test_visualizations.png', dpi=150, bbox_inches='tight')
        print("\nVisualizations saved to 'api_test_visualizations.png'")
        
        return fig

def main():
    """Main function to run all tests"""
    tester = GitHubAPITester()
    
    print("GitHub API Rate Limit Testing")
    print("=" * 50)
    
    # Run different test patterns
    tester.test_burst_pattern(10)
    tester.test_sustained_pattern(10, 1)
    tester.test_varied_delays([0.1, 0.5, 1, 2, 5])
    
    # Save and analyze results
    tester.save_results()
    df = tester.analyze_results()
    
    # Create visualizations
    if len(tester.results) > 0:
        tester.create_visualizations(df)
    
    return tester

if __name__ == "__main__":
    main()