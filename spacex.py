#!/usr/bin/env python3
"""
SpaceX Launches CLI Tool
Fetches and analyzes SpaceX launch data from the public API.
"""

import requests
import argparse
from datetime import datetime
from typing import List, Dict, Optional
import json
import time
import sys


class SpaceXAPI:
    """Wrapper for SpaceX API interactions with improved error handling."""
    
    BASE_URL = "https://api.spacexdata.com/v4"
    MAX_RETRIES = 3
    RETRY_DELAY = 1  # seconds
    
    @staticmethod
    def _make_request(url: str, params: Optional[Dict] = None, retries: int = MAX_RETRIES) -> Optional[Dict | List[Dict]]:
        """
        Make an API request with retry logic and better error handling.
        
        Args:
            url: API endpoint URL
            params: Query parameters
            retries: Number of retry attempts remaining
            
        Returns:
            JSON response data or None on failure
        """
        for attempt in range(retries):
            try:
                response = requests.get(url, params=params, timeout=10)
                
                # Check for rate limiting (429)
                if response.status_code == 429:
                    retry_after = int(response.headers.get('Retry-After', 60))
                    print(f"⚠️  Rate limited. Waiting {retry_after} seconds...")
                    time.sleep(retry_after)
                    continue
                
                # Check for server errors (5xx) - these are retryable
                if 500 <= response.status_code < 600:
                    if attempt < retries - 1:
                        wait_time = SpaceXAPI.RETRY_DELAY * (2 ** attempt)  # Exponential backoff
                        print(f"⚠️  Server error ({response.status_code}). Retrying in {wait_time}s... (Attempt {attempt + 1}/{retries})")
                        time.sleep(wait_time)
                        continue
                    else:
                        print(f"❌ Server error ({response.status_code}): SpaceX API is experiencing issues.")
                        return None
                
                # Check for client errors (4xx) - these are NOT retryable
                if 400 <= response.status_code < 500:
                    print(f"❌ Client error ({response.status_code}): {response.text}")
                    return None
                
                # Success!
                response.raise_for_status()
                return response.json()
                
            except requests.Timeout:
                if attempt < retries - 1:
                    print(f"⚠️  Request timeout. Retrying... (Attempt {attempt + 1}/{retries})")
                    time.sleep(SpaceXAPI.RETRY_DELAY)
                    continue
                else:
                    print("❌ Request timeout: The API is not responding. Please try again later.")
                    return None
                    
            except requests.ConnectionError:
                if attempt < retries - 1:
                    print(f"⚠️  Connection error. Retrying... (Attempt {attempt + 1}/{retries})")
                    time.sleep(SpaceXAPI.RETRY_DELAY)
                    continue
                else:
                    print("❌ Connection error: Unable to reach SpaceX API. Check your internet connection.")
                    return None
                    
            except requests.RequestException as e:
                print(f"❌ Unexpected error: {e}")
                return None
        
        return None
    
    @staticmethod
    def get_launches(limit: Optional[int] = None) -> List[Dict]:
        """Fetch SpaceX launches from the API."""
        url = f"{SpaceXAPI.BASE_URL}/launches"
        params = {}
        if limit:
            params['limit'] = limit
        
        result = SpaceXAPI._make_request(url, params)
        return result if result is not None else []
    
    @staticmethod
    def get_latest_launch() -> Optional[Dict]:
        """Fetch the latest SpaceX launch."""
        url = f"{SpaceXAPI.BASE_URL}/launches/latest"
        return SpaceXAPI._make_request(url)
    
    @staticmethod
    def get_upcoming_launches() -> List[Dict]:
        """Fetch upcoming SpaceX launches."""
        url = f"{SpaceXAPI.BASE_URL}/launches/upcoming"
        result = SpaceXAPI._make_request(url)
        return result if result is not None else []


class LaunchAnalyzer:
    """Analyze and display SpaceX launch data."""
    
    @staticmethod
    def format_launch(launch: Dict) -> str:
        """Format a single launch for display."""
        name = launch.get('name', 'Unknown')
        date_utc = launch.get('date_utc', '')
        success = launch.get('success')
        details = launch.get('details', 'No details available')
        
        # Format date
        if date_utc:
            try:
                dt = datetime.fromisoformat(date_utc.replace('Z', '+00:00'))
                formatted_date = dt.strftime('%Y-%m-%d %H:%M:%S UTC')
            except:
                formatted_date = date_utc
        else:
            formatted_date = 'Unknown'
        
        # Format success status
        if success is True:
            status = "✓ Success"
        elif success is False:
            status = "✗ Failure"
        else:
            status = "? Unknown"
        
        output = f"""
{'='*70}
Mission: {name}
Date: {formatted_date}
Status: {status}
Details: {details}
{'='*70}
"""
        return output
    
    @staticmethod
    def display_launches(launches: List[Dict]):
        """Display multiple launches."""
        if not launches:
            print("No launches found.")
            return
        
        print(f"\nFound {len(launches)} launches:\n")
        for launch in launches:
            print(LaunchAnalyzer.format_launch(launch))
    
    @staticmethod
    def get_success_rate(launches: List[Dict]) -> Dict[str, float]:
        """Calculate success rate from launches."""
        total = 0
        successful = 0
        failed = 0
        unknown = 0
        
        for launch in launches:
            success = launch.get('success')
            if success is True:
                successful += 1
                total += 1
            elif success is False:
                failed += 1
                total += 1
            else:
                unknown += 1
        
        success_rate = (successful / total * 100) if total > 0 else 0
        
        return {
            'total': total + unknown,
            'successful': successful,
            'failed': failed,
            'unknown': unknown,
            'success_rate': success_rate
        }
    
    @staticmethod
    def display_statistics(launches: List[Dict]):
        """Display launch statistics."""
        stats = LaunchAnalyzer.get_success_rate(launches)
        
        print("\n" + "="*70)
        print("SPACEX LAUNCH STATISTICS")
        print("="*70)
        print(f"Total Launches: {stats['total']}")
        print(f"Successful: {stats['successful']}")
        print(f"Failed: {stats['failed']}")
        print(f"Unknown Status: {stats['unknown']}")
        print(f"Success Rate: {stats['success_rate']:.2f}%")
        print("="*70 + "\n")


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='SpaceX Launches CLI - Fetch and analyze SpaceX launch data'
    )
    
    parser.add_argument(
        '-l', '--latest',
        action='store_true',
        help='Show the latest launch'
    )
    
    parser.add_argument(
        '-u', '--upcoming',
        action='store_true',
        help='Show upcoming launches'
    )
    
    parser.add_argument(
        '-a', '--all',
        action='store_true',
        help='Show all launches'
    )
    
    parser.add_argument(
        '-s', '--stats',
        action='store_true',
        help='Show launch statistics'
    )
    
    parser.add_argument(
        '-n', '--number',
        type=int,
        metavar='N',
        help='Limit number of results to N'
    )
    
    args = parser.parse_args()
    
    # Default to latest if no arguments provided
    if not any([args.latest, args.upcoming, args.all, args.stats]):
        args.latest = True
    
    api = SpaceXAPI()
    analyzer = LaunchAnalyzer()
    
    if args.latest:
        print("\nFetching latest launch...")
        launch = api.get_latest_launch()
        if launch:
            print(analyzer.format_launch(launch))
    
    elif args.upcoming:
        print("\nFetching upcoming launches...")
        launches = api.get_upcoming_launches()
        if args.number:
            launches = launches[:args.number]
        analyzer.display_launches(launches)
    
    elif args.all:
        print("\nFetching all launches...")
        launches = api.get_launches(limit=args.number)
        if args.stats:
            analyzer.display_statistics(launches)
        else:
            analyzer.display_launches(launches)
    
    elif args.stats:
        print("\nFetching launches for statistics...")
        launches = api.get_launches()
        analyzer.display_statistics(launches)


if __name__ == "__main__":
    main()
