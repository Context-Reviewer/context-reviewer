import argparse
import os
import sys
import logging
from pathlib import Path
from extractor.browser import BrowserManager
from extractor.discovery import extract_post_links
from extractor.normalization import extract_post_data
from extractor.comments import extract_comments
from analysis.fusion import fuse_data, save_fusion
from analysis.engine import AnalysisEngine
from analysis.reporter import generate_report
from site_gen.renderer import render_site
from utils.logger import setup_logger
from utils.hashing import compute_hash
import json

logger = setup_logger("main")

def main():
    parser = argparse.ArgumentParser(description="Context Reviewer Pipeline")
    parser.add_argument("--group-url", help="URL of the Facebook group")
    parser.add_argument("--target-name", required=True, help="Name of the target user to extract")
    parser.add_argument("--output-dir", default="output", help="Directory for all outputs")
    parser.add_argument("--mode", choices=["live", "snapshot"], default="live", help="Execution mode")
    parser.add_argument("--input-file", help="Path to HTML snapshot (required for snapshot mode)")
    parser.add_argument("--user-data-dir", help="Path to Chrome user data dir (required for live mode)")
    parser.add_argument("--debug", action="store_true", help="Enable debug logging")
    parser.add_argument("--max-posts", type=int, default=10, help="Max posts to process")
    
    args = parser.parse_args()
    
    # Setup Logging
    if args.debug:
        logger.setLevel(logging.DEBUG)
        
    # Setup Dirs
    extract_dir = os.path.join(args.output_dir, "extract")
    site_dir = os.path.join(args.output_dir, "site")
    os.makedirs(extract_dir, exist_ok=True)
    os.makedirs(site_dir, exist_ok=True)
    
    posts_file = os.path.join(extract_dir, "posts_normalized.jsonl")
    comments_file = os.path.join(extract_dir, "target_comments.jsonl")
    fusion_file = os.path.join(extract_dir, "fusion.jsonl")
    report_file = os.path.join(extract_dir, "report.json")
    
    # ---------------------------------------------------------
    # STAGE 1-3: EXTRACTION
    # ---------------------------------------------------------
    
    if args.mode == "live":
        if not args.group_url:
            logger.error("Live mode requires --group-url")
            sys.exit(1)
        if not args.user_data_dir:
            logger.error("Live mode requires --user-data-dir")
            sys.exit(1)
            
        browser = BrowserManager(mode="live", user_data_dir=args.user_data_dir, headless=not args.debug)
        browser.start()
        page = browser.get_page()
        
        # 1. Discovery
        logger.info("Stage 1: Discovery")
        links = extract_post_links(page, args.group_url, max_posts=args.max_posts)
        logger.info(f"Discovered {len(links)} post links.")
        
        # 2. Normalization & 3. Comments
        logger.info("Stage 2 & 3: Normalization and Comment Extraction")
        
        # Open files for appending/writing
        # We overwrite for a clean run
        with open(posts_file, "w", encoding="utf-8") as pf, open(comments_file, "w", encoding="utf-8") as cf:
            for link in links:
                # Normalize Post
                post_data = extract_post_data(page, link)
                if post_data:
                    pf.write(json.dumps(post_data) + "\n")
                    
                    # Extract Comments
                    comments = extract_comments(page, link, args.target_name)
                    for c in comments:
                        cf.write(json.dumps(c) + "\n")
                        
        browser.close()
        
    elif args.mode == "snapshot":
        if not args.input_file:
            logger.error("Snapshot mode requires --input-file")
            sys.exit(1)
            
        browser = BrowserManager(mode="snapshot")
        browser.start()
        
        with open(args.input_file, "r", encoding="utf-8") as f:
            html_content = f.read()
            
        browser.load_snapshot(html_content)
        page = browser.get_page()
        
        # In snapshot mode, we assume the snapshot IS the post page.
        # We can try to extract post data and comments from it.
        # We use a dummy URL.
        dummy_url = "http://snapshot/post/1"
        
        post_data = extract_post_data(page, dummy_url, navigate=False)
        comments = extract_comments(page, dummy_url, args.target_name, max_rounds=1, navigate=False)
        
        with open(posts_file, "w", encoding="utf-8") as pf, open(comments_file, "w", encoding="utf-8") as cf:
            if post_data:
                pf.write(json.dumps(post_data) + "\n")
            for c in comments:
                cf.write(json.dumps(c) + "\n")
                
        browser.close()
        
    # ---------------------------------------------------------
    # STAGE 4: FUSION
    # ---------------------------------------------------------
    logger.info("Stage 4: Fusion")
    if os.path.exists(posts_file) and os.path.exists(comments_file):
        fusion_records = fuse_data(posts_file, comments_file)
        save_fusion(fusion_records, fusion_file)
    else:
        logger.warning("Extraction artifacts missing. Skipping fusion.")
        sys.exit(1)

    # ---------------------------------------------------------
    # STAGE 5-6: ANALYSIS & REPORT
    # ---------------------------------------------------------
    logger.info("Stage 5 & 6: Analysis and Reporting")
    rules_dir = Path(__file__).resolve().parent / "analysis" / "rules"
    engine = AnalysisEngine(rules_dir)
    
    per_record_analysis = []

    for record in fusion_records:
        analysis_meta = engine.analyze_record(record)
        record["analysis"] = analysis_meta
        per_record_analysis.append(analysis_meta)

    generate_report(fusion_records, per_record_analysis, report_file)
    
    # ---------------------------------------------------------
    # STAGE 7: SITE GENERATION
    # ---------------------------------------------------------
    logger.info("Stage 7: Site Generation")
    render_site(report_file, site_dir)
    
    logger.info(f"Pipeline complete. Output available in {args.output_dir}")

if __name__ == "__main__":
    main()
