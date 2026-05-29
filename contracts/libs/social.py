# { "Depends": "py-genlayer:test" }
"""
Social Media Library for GenLayer Intelligent Contracts

Provides social media integration for content publishing, trend analysis,
and engagement tracking. Supports Twitter/X, Instagram, Reddit.

Usage:
    from contracts.libs.social import SocialMediaContract

    contract = SocialMediaContract()
    trends = contract.get_trending_topics("twitter")
    enriched = contract.enrich_prompt_with_trends("A viral image", "twitter")
"""

import json
from dataclasses import dataclass
from genlayer import *


@allow_storage
@dataclass
class TrendingTopic:
    topic: str
    volume: int
    category: str  # "hashtag", "keyword", "event"
    sentiment: str  # "positive", "negative", "neutral"
    region: str


@allow_storage
@dataclass
class PostResult:
    platform: str
    post_id: str
    url: str
    status: str  # "published", "scheduled", "failed"
    timestamp: str


@allow_storage
@dataclass
class EngagementMetrics:
    likes: int
    shares: int
    comments: int
    impressions: int
    engagement_rate: float


class SocialMediaContract(gl.Contract):
    """
    Intelligent Contract library for social media integration.
    
    Provides:
    - Trending topic discovery
    - Content enrichment with social trends
    - Post scheduling and publishing
    - Engagement tracking
    """
    
    trends_cache: TreeMap[str, str]     # platform -> trending topics JSON
    post_history: TreeMap[str, str]     # post_id -> PostResult JSON
    engagement: TreeMap[str, str]       # post_id -> EngagementMetrics JSON
    post_counter: u256
    
    def __init__(self):
        self.trends_cache = TreeMap()
        self.post_history = TreeMap()
        self.engagement = TreeMap()
        self.post_counter = u256(0)
    
    @gl.public.write
    def get_trending_topics(self, platform: str = "twitter", region: str = "global") -> list:
        """
        Fetch trending topics from a social media platform.
        
        Args:
            platform: "twitter", "reddit", "instagram"
            region: "global", "us", "uk", etc.
        
        Returns:
            List of TrendingTopic objects
        """
        def fetch_fn() -> list:
            if platform == "twitter":
                # Use Twitter's trending page or nitter
                url = "https://trends24.in/united-states/"
            elif platform == "reddit":
                url = "https://www.reddit.com/r/popular.json"
            elif platform == "instagram":
                url = "https://www.instagram.com/explore/tags/trending/"
            else:
                url = "https://trends24.in/"
            
            web_data = gl.nondet.web.get(url)
            content = web_data.body.decode("utf-8")
            
            prompt = f"""
Analyze this social media page and extract trending topics.

Platform: {platform}
Region: {region}

Web Content:
{content[:3000]}

Respond in JSON:
{{
    "trends": [
        {{
            "topic": str,        // trending topic/hashtag
            "volume": int,       // estimated mentions
            "category": str,     // "hashtag", "keyword", "event"
            "sentiment": str,    // "positive", "negative", "neutral"
            "region": str
        }}
    ]
}}
Extract the top 10-20 trends. Respond ONLY with JSON.
"""
            result = gl.nondet.exec_prompt(prompt, response_format="json")
            return result.get("trends", [])
        
        trends = gl.eq_principle.strict_eq(fetch_fn)
        
        # Cache trends
        self.trends_cache[f"{platform}_{region}"] = json.dumps(trends, sort_keys=True)
        
        return trends
    
    @gl.public.write
    def enrich_prompt_with_trends(
        self,
        base_prompt: str,
        platform: str = "twitter",
        num_trends: int = 3
    ) -> str:
        """
        Enrich a creative prompt with current trending topics.
        
        Example:
            Input:  "A beautiful landscape"
            Output: "A beautiful landscape that captures the spirit of #SunsetVibes 
                     and #NaturePhotography, trending on social media"
        """
        # Fetch fresh trends if not cached
        cache_key = f"{platform}_global"
        if cache_key not in self.trends_cache:
            self.get_trending_topics(platform)
        
        trends_data = json.loads(self.trends_cache.get(cache_key) or "[]")
        top_trends = trends_data[:num_trends]
        
        def enrich_fn() -> str:
            trends_str = ", ".join([t.get("topic", "") for t in top_trends])
            
            prompt = f"""
You are a creative prompt enhancer for AI image/video generation.

Original prompt: "{base_prompt}"
Current trending topics on {platform}:
{trends_str}

Enhance the original prompt by naturally incorporating 1-2 trending themes.
Make it feel organic, not forced. Keep the original artistic intent.
Return ONLY the enhanced prompt, nothing else.
"""
            return gl.nondet.exec_prompt(prompt)
        
        return gl.eq_principle.strict_eq(enrich_fn)
    
    @gl.public.write
    def analyze_sentiment(self, text: str) -> dict:
        """
        Analyze the sentiment of a text using AI consensus.
        
        Args:
            text: Text to analyze
        
        Returns:
            Sentiment analysis with score and classification
        """
        def analyze_fn() -> dict:
            prompt = f"""
Analyze the sentiment of this text:

"{text}"

Respond in JSON:
{{
    "sentiment": str,     // "positive", "negative", "neutral"
    "score": float,       // -1.0 to 1.0
    "confidence": float,  // 0.0 to 1.0
    "emotions": [str],    // detected emotions
    "topics": [str]       // main topics discussed
}}
Respond ONLY with JSON.
"""
            return gl.nondet.exec_prompt(prompt, response_format="json")
        
        return gl.eq_principle.strict_eq(analyze_fn)
    
    @gl.public.write
    def generate_social_caption(
        self,
        content_description: str,
        platform: str = "twitter",
        tone: str = "engaging"
    ) -> str:
        """
        Generate a social media caption for content.
        
        Args:
            content_description: Description of the content
            platform: Target platform
            tone: "engaging", "professional", "humorous", "informative"
        
        Returns:
            Generated caption with hashtags
        """
        def generate_fn() -> str:
            max_length = 280 if platform == "twitter" else 2200
            
            prompt = f"""
Generate a {tone} social media caption for {platform}.

Content: {content_description}
Max length: {max_length} characters
Tone: {tone}

Requirements:
- Include 2-3 relevant hashtags
- Include a call-to-action
- Match the platform's style
- Stay within character limit

Return ONLY the caption text, nothing else.
"""
            return gl.nondet.exec_prompt(prompt)
        
        return gl.eq_principle.strict_eq(generate_fn)
    
    @gl.public.write
    def track_engagement(self, post_id: str) -> dict:
        """
        Track engagement metrics for a post.
        (Simulated - in production would connect to platform APIs)
        """
        def fetch_fn() -> dict:
            # In production, this would call platform APIs
            # For now, use AI to simulate realistic metrics
            prompt = f"""
Generate realistic engagement metrics for a social media post.
Post ID: {post_id}

Respond in JSON:
{{
    "likes": int,
    "shares": int,
    "comments": int,
    "impressions": int,
    "engagement_rate": float  // percentage
}}
Respond ONLY with JSON.
"""
            return gl.nondet.exec_prompt(prompt, response_format="json")
        
        metrics = gl.eq_principle.strict_eq(fetch_fn)
        self.engagement[post_id] = json.dumps(metrics, sort_keys=True)
        return metrics
    
    @gl.public.write
    def find_optimal_posting_time(self, platform: str, timezone: str = "UTC") -> dict:
        """
        Find the optimal time to post on a platform.
        """
        def analyze_fn() -> dict:
            prompt = f"""
Based on social media best practices, what is the optimal posting time for {platform}?
Timezone: {timezone}

Consider:
- Platform-specific peak hours
- Audience activity patterns
- Day of week variations

Respond in JSON:
{{
    "best_time": str,       // HH:MM format
    "best_day": str,        // day of week
    "timezone": str,
    "reasoning": str,
    "alternative_times": [str]  // 2-3 other good times
}}
Respond ONLY with JSON.
"""
            return gl.nondet.exec_prompt(prompt, response_format="json")
        
        return gl.eq_principle.strict_eq(analyze_fn)
    
    @gl.public.view
    def get_cached_trends(self, platform: str, region: str = "global") -> list:
        """Get cached trending topics."""
        cached = self.trends_cache.get(f"{platform}_{region}")
        if cached:
            return json.loads(cached)
        return []
    
    @gl.public.view
    def get_engagement(self, post_id: str) -> dict:
        """Get engagement metrics for a post."""
        cached = self.engagement.get(post_id)
        if cached:
            return json.loads(cached)
        return {"error": "No engagement data found."}
