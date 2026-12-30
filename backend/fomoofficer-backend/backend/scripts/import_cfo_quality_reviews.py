"""Import sanitized published QA grades; never imports a private capture.

python -m backend.scripts.import_cfo_quality_reviews --manifest FILE --report FILE
"""
import argparse
from backend.services.cfo_quality_import_service import load_manifest,import_manifest

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest',required=True)
    parser.add_argument('--report',required=True,help='Exact published sanitized report matching manifest digest')
    args=parser.parse_args()
    try:manifest,digest=load_manifest(args.manifest,args.report)
    except Exception:raise SystemExit('quality_import_validation_failed') from None
    from backend.utils.db import get_db_connection
    conn=get_db_connection()
    try:
        with conn:
            result=import_manifest(conn,manifest,digest)
        print(result)
    except Exception:
        conn.rollback();raise SystemExit('quality_import_transaction_failed') from None
    finally:conn.close()

if __name__=='__main__':main()
