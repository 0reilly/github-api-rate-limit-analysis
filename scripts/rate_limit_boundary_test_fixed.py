#!/usr/bin/env python3
"""
GitHub API Rate Limit Boundary Testing
Tests what happens when approaching and exceeding rate limits
"""

import requests
import time
import json
from datetime import datetime
import matplotlib.pyplot as plt
import pandas as pd

class RateLimitBoundaryTester:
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
                'success': response.status_code == 200,
                'headers': dict(response.headers)
            }
            
            self.results.append(result)
            
            print(f"Request {request_id}: Status {response.status_code}, Time: {response_time:.2f}ms, Remaining: {rate_limit_remaining}")
            
            return result
            
        except requests.exceptions.RequestException as e:
            print(f"Request {request_id} failed: {e}")
            return None
    
    def test_rate_limit_exhaustion(self, max_requests=70):
        """Test what happens when we exhaust the rate limit"""
        print(f"\n=== Testing Rate Limit Exhaustion (up to {max_requests} requests) ===")
        
        for i in range(max_requests):
            result = self.make_request(f"exhaustion_{i}")
            
            # Check if we hit rate limit
            if result and result['status_code'] == 403:
                print(f"\n*** RATE LIMIT HIT at request {i} ***")
                print(f"Rate limit headers: {result['rate_limit_remaining']}/{result['rate_limit_limit']}")
                break
            
            # Check if we're getting close
            if result and result['rate_limit_remaining'] != 'N/A':
                remaining = int(result['rate_limit_remaining'])
                if remaining <= 5:
                    print(f"Warning: Only {remaining} requests remaining")
    
    def test_retry_after_rate_limit(self):
        """Test behavior after hitting rate limit"""
        print(f"\n=== Testing Retry After Rate Limit ===")
        
        # Wait a bit to see if rate limit resets
        print("Waiting 10 seconds to check rate limit reset...")
        time.sleep(10)
        
        # Try a few more requests
        for i in range(3):
            self.make_request(f"retry_{i}", 1)
    
    def analyze_rate_limit_behavior(self):
        """Analyze rate limit patterns and behavior"""
        if not self.results:
            print("No results to analyze")
            return
            
        df = pd.DataFrame(self.results)
        
        print("\n=== RATE LIMIT BEHAVIOR ANALYSIS ===")
        print(f"Total requests: {len(df)}")
        print(f"Successful requests (200): {len(df[df['success'] == True])}")
        print(f"Rate limited requests (403): {len(df[df['status_code'] == 403])}")
        
        # Find when rate limit was hit
        rate_limited_requests = df[df['status_code'] == 403]
        if not rate_limited_requests.empty:
            first_rate_limit = rate_limited_requests.iloc[0]
            print(f"\nFirst rate limit hit at request: {first_rate_limit['request_id']}")
            print(f"Rate limit remaining at hit: {first_rate_limit['rate_limit_remaining']}")
        
        # Analyze response times before and after rate limit
        successful_requests = df[df['success'] == True]
        if len(successful_requests) > 0:
            print(f"\nResponse Time Analysis for Successful Requests:")
            print(f"  Min: {successful_requests['response_time_ms'].min():.2f}ms")
            print(f"  Max: {successful_requests['response_time_ms'].max():.2f}ms")
            print(f"  Mean: {successful_requests['response_time_ms'].mean():.2f}ms")
        
        # Rate limit usage pattern
        rate_limits = [int(r) for r in df['rate_limit_remaining'] if r != 'N/A']
        if rate_limits:
            print(f"\nRate Limit Usage Pattern:")
            print(f"  Initial remaining: {rate_limits[0]}")
            print(f"  Final remaining: {rate_limits[-1]}")
            print(f"  Total requests made: {len(rate_limits)}")
            print(f"  Rate limit efficiency: {(rate_limits[0] - rate_limits[-1]) / len(rate_limits):.2f} requests per API call")
        
        return df
    
    def create_detailed_visualizations(self, df):
        """Create detailed visualizations of rate limit behavior"""
        plt.style.use('seaborn-v0_8')
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 10))
        
        # Plot 1: Rate limit remaining over time
        rate_limits = [int(r) if r != 'N/A' else 0 for r in df['rate_limit_remaining']]
        ax1.plot(range(len(df)), rate_limits, 'g-o', alpha=0.7, markersize=4)
        ax1.set_title('Rate Limit Remaining Over Requests')
        ax1.set_xlabel('Request Number')
        ax1.set_ylabel('Rate Limit Remaining')
        ax1.grid(True, alpha=0.3)
        
        # Highlight rate limit hits
        rate_limit_hits = df[df['status_code'] == 403]
        if not rate_limit_hits.empty:
            for idx in rate_limit_hits.index:
                ax1.axvline(x=idx, color='red', linestyle='--', alpha=0.7, label='Rate Limit Hit' if idx == rate_limit_hits.index[0] else "")
        
        # Plot 2: Response times with status codes
        colors = ['green' if status == 200 else 'red' if status == 403 else 'orange' for status in df['status_code']]
        ax2.scatter(range(len(df)), df['response_time_ms'], c=colors, alpha=0.7, s=50)
        ax2.set_title('Response Times by Status Code')
        ax2.set_xlabel('Request Number')
        ax2.set_ylabel('Response Time (ms)')
        ax2.grid(True, alpha=0.3)
        
        # Add legend for status codes
        from matplotlib.patches import Patch
        legend_elements = [
            Patch(facecolor='green', label='200 OK'),
            Patch(facecolor='red', label='403 Rate Limited')
        ]
        ax2.legend(handles=legend_elements)
        
        # Plot 3: Cumulative requests vs rate limit
        cumulative_requests = range(1, len(df) + 1)
        ax3.plot(cumulative_requests, rate_limits, 'b-', alpha=0.7)
        ax3.set_title('Rate Limit Usage Pattern')
        ax3.set_xlabel('Cumulative Requests')
        ax3.set_ylabel('Rate Limit Remaining')
        ax3.grid(True, alpha=0.3)
        
        # Plot 4: Request timing distribution
        request_times = pd.to_datetime(df['timestamp'])
        time_diffs = [(request_times.iloc[i] - request_times.iloc[0]).total_seconds() for i in range(len(df))]
        ax4.plot(time_diffs, df['response_time_ms'], 'o-', color='purple', alpha=0.7, markersize=4)
        ax4.set_title('Response Times Over Test Duration')
        ax4.set_xlabel('Time Since Start (seconds)')
        ax4.set_ylabel('Response Time (ms)')
        ax4.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('rate_limit_boundary_analysis.png', dpi=150, bbox_inches='tight')
        print("\nDetailed visualizations saved to 'rate_limit_boundary_analysis.png'")
        
        return fig
    
    def save_results(self, filename="rate_limit_boundary_results.json"):
        """Save results to JSON file"""
        with open(filename, 'w') as f:
            json.dump(self.results, f, indent=2)
        print(f"\nResults saved to {filename}")

def main():
    """Main function to run boundary tests"""
    tester = RateLimitBoundaryTester()
    
    print("GitHub API Rate Limit Boundary Testing")
    print("=" * 50)
    
    # Test rate limit exhaustion
    tester.test_rate_limit_exhaustion(70)
    
    # Test retry behavior
    tester.test_retry_after_rate_limit()
    
    # Save and analyze results
    tester.save_results()
    df = tester.analyze_rate_limit_behavior()
    
    # Create detailed visualizations
    if len(tester.results) > 0:
        tester.create_detailed_visualizations(df)
    
    return tester

if __name__ == "__main__":
    main()