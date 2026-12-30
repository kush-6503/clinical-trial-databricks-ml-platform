import argparse,json
from .generator import generate
from .local_pipeline import process
from .modeling import train

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['generate','local-pipeline','train-local','all-local'])
    p.add_argument('--output',default='data/raw');p.add_argument('--seed',type=int,default=42)
    args=p.parse_args()
    if args.action in ('generate','all-local'): print('generated:',generate(args.output,args.seed))
    if args.action in ('local-pipeline','all-local'): print('quality:',json.dumps(process(args.output,'results/local'),indent=2))
    if args.action in ('train-local','all-local'): print('metrics:',json.dumps(train('results/local/gold_ml_features.csv','results/local/ml',args.seed),indent=2))
if __name__=='__main__':main()
