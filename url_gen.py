import json


def main():
    
    provs = {
        f'UK_MLR_Reg.{n}': f'https://www.legislation.gov.uk/uksi/2017/692/regulation/{n}/data.html'
        for n in range(1, 46)
    }
    
    with open('uk_mlr_links.json', 'w') as f:
        json.dump(provs, f, indent=4)
    
    
    
if __name__ == '__main__':
    main() 