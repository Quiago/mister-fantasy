import aiohttp
import json
import asyncio
import logging
from rich.console import Console
from rich.logging import RichHandler
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
    TimeRemainingColumn,
)

# Set up logging
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Create a file handler for error messages
fh = logging.FileHandler('error.log')
fh.setLevel(logging.ERROR)

# Create a console handler for info messages
ch = logging.StreamHandler()
ch.setLevel(logging.INFO)

# Create a formatter and set it for both handlers
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
fh.setFormatter(formatter)
ch.setFormatter(formatter)

# Add the handlers to the logger
logger.addHandler(fh)
logger.addHandler(ch)

cookies = {
    'PHPSESSID': '44ca9caaf4a2d77f365c6e614af8861d',
    'referer': 'https%3A%2F%2Fwww.google.com%2F',
    'didomi_token': 'eyJ1c2VyX2lkIjoiMTk5NWNmMzctNTI1Zi02YTc2LWIwODktMDMxOTc5M2E4Y2EwIiwiY3JlYXRlZCI6IjIwMjUtMDktMThUMTM6MTE6MjMuMTczWiIsInVwZGF0ZWQiOiIyMDI1LTA5LTE4VDEzOjExOjI0Ljc1OFoiLCJ2ZW5kb3JzIjp7ImVuYWJsZWQiOlsiZ29vZ2xlIiwiYzpwaWFuby1ic1hwclg4dyIsImM6bHVjaWRob2xkLXlmdGJXVGY3IiwiYzpzYWxlc2ZvcmNlLUI0WEI1UU5aIiwiYzpsaXZlZnlyZS00Y2JOV1lFeiIsImM6eW91dHViZS1EV3RqQ1VLYiIsImM6YWNjZW5nYWdlLUVXRUx4MzRnIiwiYzpjaGFydGJlYXQtaHhLaEZiQXciLCJjOmFtYXpvbmFkcy05YzVUTkdhaiIsImM6dHdpdHRlcndpLXdVbUJubkt5IiwiYzpmYWNlYm9va3ctMmthN1Z3UTgiLCJjOmdvb2dsZW9wdC1RaGlBZG1WYSIsImM6Z2djcm9sbHVwLW5OSGVpMmFXIiwiYzpmYWNlYm9va2EtZnJVOU01SlkiLCJjOmdvb2dsZWFuYS1HMmJzRUp5VCIsImM6Z29vZ2xlYXVkLUxEalZZa2VhIiwiYzppbnN0YWdyYW0tdFdtSmdKcHEiLCJjOm5ldHF1ZXN0LU4yblc0ZnBHIiwiYzpwcm9jdGVyYW4tSzROdzh4TUMiLCJjOmNvbXNjb3JlLWpVRmM5aWNZIiwiYzpzcG90aW0tM0ZLSDYyeUMiLCJjOnl1c3AtejhOaTQ0Wk0iLCJjOndlbWFzc21lZC1QR1o2M0Z4WSIsImM6ZXZvbG9rLWl6S3o3QVlWIiwiYzp2aWRlb2xvZ3kiLCJjOmdvb2dsZWZpci1IOGtjaUZKRyIsImM6bGFsaWdhLVk2WVEyMlJSIiwiYzphZHN2aXUtVlQyNm0zUWIiLCJjOm1pY3Jvc29mdCIsImM6aGF2YXNtZWRpLUJBRzdwSkRlIiwiYzpmcmFjdGlvbmFsLW4yallERlBOIl19LCJwdXJwb3NlcyI6eyJlbmFibGVkIjpbImRldmljZV9jaGFyYWN0ZXJpc3RpY3MiLCJnZW9sb2NhdGlvbl9kYXRhIl19LCJ2ZW5kb3JzX2xpIjp7ImVuYWJsZWQiOlsiZ29vZ2xlIl19LCJ2ZXJzaW9uIjoyLCJhYyI6IkRIYUJzQUVZQUxJQVhRQTJBQjZBRXFBTVFBbTRCaWdEUGdIbWdQY0E5NENIQUVsZ00xQWVxQkJzQ0lnRVJ3SWtnUlRBbEVCTFVDZmdGRlFMRGdXcEF4RUJuTURVNEhLQU9uQWRXQTdDQjdFRURBSXpRU0dBbk9CTzhDZ2dGQjRLVWdVNmdyUEJhQUMwWUZzZ0xuUVhrZ3c2QmljREc0R093QUFBLkRIYUJzQUVZQUxJQVhRQTJBQjZBRXFBTVFBbTRCaWdEUGdIbWdQY0E5NENIQUVsZ00xQWVxQkJzQ0lnRVJ3SWtnUlRBbEVCTFVDZmdGRlFMRGdXcEF4RUJuTURVNEhLQU9uQWRXQTdDQjdFRURBSXpRU0dBbk9CTzhDZ2dGQjRLVWdVNmdyUEJhQUMwWUZzZ0xuUVhrZ3c2QmljREc0R093QUFBIn0=',
    'euconsent-v2': 'CQX8PMAQX8PMAAHABBENB8FsAP_gAEPgAAiQLmtR_G__bWlr-b73aftkeYxP9_hr7sQxBgbJk24FzLvW_JwXx2E5NAzatqIKmRIAu3TBIQNlHJDURVCgKIgVryDMaEyUoTNKJ6BkiFMRI2NYCFxvm4pjeQCY5vr99lc1mB-N7dr82dzyy6hHn3a5_2S1WJCdIYetDfv8ZBKT-9IEd_x8v4v4_F7pE2-eS1n_pGvp6D9-Yns_dBmx9_baffzPn__rl_e7X_vf_n37v943H77v____f_-7_-C5gAJhoVEEZZECIRKBhBAgAUFYQAUCAIAAEgaICAEwYFOQMAF1hMgBACgAGCAEAAIMAAQAACQAIRABQAQCAACAQKAAMACAICAAgYAAwAWIgEAAIDoGKYEEAgWACRmVQaYEoACQQEtlQgkAwIK4QhFngEECImCgAABAAKAgAAeCwEJJASsSCALiCaAAAgAACiBAgRSNmAIKAzRaA8GT6MjTAMHzBMkpkGQBMEZCSbEJvQmHikKIUEOQGxSzAAAA.f_wACHwAAAAA',
    'g_csrf_token': 'afda3d121cb1dd15',
    'token': 'eyJhbGciOiJFUzI1NiJ9.eyJleHAiOiIxNzU4MjAxMzk3IiwidXNlcmlkIjoiMTM2NzM3OSIsImFsZyI6IkVTMjU2In0.01dVP7smiXQb3kF5w4ctYL3xUAKxlTvabfTZ5ax_4LWI7QCaLzr8zTIwtIIptRuGoI0k2v5fohAUqhH1XWfCkw',
    'refresh-token': 'eyJhbGciOiJFUzI1NiJ9.eyJleHAiOiI0OTEzODc0Njk3IiwicmVmcmVzaCI6Im1QZ0pQVzNtWGJFcHp0UjY5U0VNcyIsImlkX3Rva2VuX2xpZmV0aW1lX2luX21pbiI6IjUiLCJhbGciOiJFUzI1NiJ9.8RYJnlL7EMdmAX39ad-hjXlfy4rUooFkMPpTaYrvejAqjuBctnOICnhag0h76QMubMcO6iKbEemsM73Py6qluA',
    'authenticated': 'true',
    'sui_1pc': '1758201099880A7F122CC3F0EA5BC72963F28BC8441634F08828F3CD',
    'fg_last_seen': '2025-09-18',
    'goodbye-ads-seen': '1',
    '_gid': 'GA1.2.521286323.1758201100',
    '___iat_ses': '824DE2000DBD5367',
    '_cc_id': 'c45850bfe85a0ce01a10b7f76cb69774',
    'panoramaId_expiry': '1758805901257',
    'panoramaId': '5d2539ad7e9aeb6db1d3abcd5a3a4945a702d74d694b3ea0e7034824ed57ce26',
    'panoramaIdType': 'panoIndiv',
    '__gads': 'ID=7d92ca8922f7986f:T=1758201100:RT=1758201100:S=ALNI_MY1OkwZNyAZyL78sGq3KnGfIsoi_w',
    '__gpi': 'UID=0000128d85b78649:T=1758201100:RT=1758201100:S=ALNI_MYIFJ3uATfvw4osg8xH8Y_C0JF-SQ',
    '__eoi': 'ID=0b39c46d8009dfb9:T=1758201100:RT=1758201100:S=AA-AfjbebuIyy7aZOvYPtZMHCUzm',
    'FCNEC': '%5B%5B%22AKsRol9QZL_K74BeTMzK-Q1sqkBgFivcoKKmwGf3Ef4sKdBYvpTmZlT_0jxzIhxlrIDFoNN6NMxgOe_kjG_jcbLuzmWKNT5xYveO6uKZcagiqu9sY7YAQIw4Mwpm_HXdteF_Wg_nOlKjsm-Y5WW0u2KU_jw2xjezaQ%3D%3D%22%5D%5D',
    'connectId': '{"ttl":86400000,"lastUsed":1758201104453,"lastSynced":1758201104453}',
    '_ga': 'GA1.2.187078838.1758201084',
    '_pubcid': '686d9d61-f0a4-4817-8c6e-eae366ee6e11',
    '_pubcid_cst': '%2BSyiLOMsiA%3D%3D',
    'pbjs-unifiedid': '%7B%22TDID%22%3A%2258a51314-914c-4e79-ab52-5a320dd88c3e%22%2C%22TDID_LOOKUP%22%3A%22TRUE%22%2C%22TDID_CREATED_AT%22%3A%222025-08-18T13%3A12%3A39%22%7D',
    'pbjs-unifiedid_cst': '%2BSyiLOMsiA%3D%3D',
    '_dc_gtm_UA-67191387-4': '1',
    'cto_bundle': 'XPfo5V9tYncxWHdxMzhBc0IydDhBZ3VDZFNCMHlNUENvN0ZKQjNrUFlDZXI0eGFZWU5QZzdZano0ODRIU1BnRGdyc0UzVVE1N2ZkUmJ2eiUyQjRjRG9Wc0ZHV1A5RG1raFRQbjJRckl0eWFnelhHZG5BbUVZRGtTYVNkeFVsSUxLSSUyRmo1SW9JMVpEOHBmWGQ2OW9EOU4zJTJCV2VScUxnMmdzRXhveDJNVGRCWkQlMkZPbmY1ZyUzRA',
    'cto_bidid': '2WoQQV9JNDZ5emZpMTBDZzJBSkxpM0FJaERBYjhRdmYwZGFwd21OSm90VnZPJTJGT3RiWlRQOUhReUF3V2dCVnNaUlFmYUs4TnM3ckttUlpvSDBQMmtGVEliMnB2RDhwVEVGUEJxVGNoWXlTVnhYa1l3TExVOVIzYmZDWVM2bTNzeEU3SXFn',
    '___iat_vis': '824DE2000DBD5367.dd04b3082fb6ee93afc0a2c7d13b7aca.1758201175520.0f1559261bc91c8ae6680dac4a180118.IJROAMJORM.11111111.1-0.dd04b3082fb6ee93afc0a2c7d13b7aca',
    '_ga_KHXQ0540MR': 'GS2.1.s1758201100$o1$g1$t1758201191$j29$l0$h0',
    '_ga_7PVNCJC9CZ': 'GS2.1.s1758201083$o1$g1$t1758201191$j43$l0$h0',
}

headers = {
    'accept': '*/*',
    'accept-language': 'en-US,en;q=0.9,es;q=0.8',
    'baggage': 'sentry-environment=prod,sentry-public_key=3c0199b62f084526b2eccf27e2eae113,sentry-trace_id=4e55feb873b94a1787697032cacd6973,sentry-sample_rate=0.05,sentry-sampled=false',
    'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
    'origin': 'https://mister.mundodeportivo.com',
    'priority': 'u=1, i',
    'referer': 'https://mister.mundodeportivo.com/market',
    'sec-ch-ua': '"Not)A;Brand";v="8", "Chromium";v="138"',
    'sec-ch-ua-mobile': '?1',
    'sec-ch-ua-platform': '"Android"',
    'sec-fetch-dest': 'empty',
    'sec-fetch-mode': 'cors',
    'sec-fetch-site': 'same-origin',
    'sentry-trace': '4e55feb873b94a1787697032cacd6973-a93d11a2ab5b95e0-0',
    'user-agent': 'Mozilla/5.0 (Linux; Android 6.0; Nexus 5 Build/MRA58N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Mobile Safari/537.36',
    'x-auth': '227fd143718003382b6dc4c78aa3b8a2',
    'x-requested-with': 'XMLHttpRequest',
    # 'cookie': 'PHPSESSID=44ca9caaf4a2d77f365c6e614af8861d; referer=https%3A%2F%2Fwww.google.com%2F; didomi_token=eyJ1c2VyX2lkIjoiMTk5NWNmMzctNTI1Zi02YTc2LWIwODktMDMxOTc5M2E4Y2EwIiwiY3JlYXRlZCI6IjIwMjUtMDktMThUMTM6MTE6MjMuMTczWiIsInVwZGF0ZWQiOiIyMDI1LTA5LTE4VDEzOjExOjI0Ljc1OFoiLCJ2ZW5kb3JzIjp7ImVuYWJsZWQiOlsiZ29vZ2xlIiwiYzpwaWFuby1ic1hwclg4dyIsImM6bHVjaWRob2xkLXlmdGJXVGY3IiwiYzpzYWxlc2ZvcmNlLUI0WEI1UU5aIiwiYzpsaXZlZnlyZS00Y2JOV1lFeiIsImM6eW91dHViZS1EV3RqQ1VLYiIsImM6YWNjZW5nYWdlLUVXRUx4MzRnIiwiYzpjaGFydGJlYXQtaHhLaEZiQXciLCJjOmFtYXpvbmFkcy05YzVUTkdhaiIsImM6dHdpdHRlcndpLXdVbUJubkt5IiwiYzpmYWNlYm9va3ctMmthN1Z3UTgiLCJjOmdvb2dsZW9wdC1RaGlBZG1WYSIsImM6Z2djcm9sbHVwLW5OSGVpMmFXIiwiYzpmYWNlYm9va2EtZnJVOU01SlkiLCJjOmdvb2dsZWFuYS1HMmJzRUp5VCIsImM6Z29vZ2xlYXVkLUxEalZZa2VhIiwiYzppbnN0YWdyYW0tdFdtSmdKcHEiLCJjOm5ldHF1ZXN0LU4yblc0ZnBHIiwiYzpwcm9jdGVyYW4tSzROdzh4TUMiLCJjOmNvbXNjb3JlLWpVRmM5aWNZIiwiYzpzcG90aW0tM0ZLSDYyeUMiLCJjOnl1c3AtejhOaTQ0Wk0iLCJjOndlbWFzc21lZC1QR1o2M0Z4WSIsImM6ZXZvbG9rLWl6S3o3QVlWIiwiYzp2aWRlb2xvZ3kiLCJjOmdvb2dsZWZpci1IOGtjaUZKRyIsImM6bGFsaWdhLVk2WVEyMlJSIiwiYzphZHN2aXUtVlQyNm0zUWIiLCJjOm1pY3Jvc29mdCIsImM6aGF2YXNtZWRpLUJBRzdwSkRlIiwiYzpmcmFjdGlvbmFsLW4yallERlBOIl19LCJwdXJwb3NlcyI6eyJlbmFibGVkIjpbImRldmljZV9jaGFyYWN0ZXJpc3RpY3MiLCJnZW9sb2NhdGlvbl9kYXRhIl19LCJ2ZW5kb3JzX2xpIjp7ImVuYWJsZWQiOlsiZ29vZ2xlIl19LCJ2ZXJzaW9uIjoyLCJhYyI6IkRIYUJzQUVZQUxJQVhRQTJBQjZBRXFBTVFBbTRCaWdEUGdIbWdQY0E5NENIQUVsZ00xQWVxQkJzQ0lnRVJ3SWtnUlRBbEVCTFVDZmdGRlFMRGdXcEF4RUJuTURVNEhLQU9uQWRXQTdDQjdFRURBSXpRU0dBbk9CTzhDZ2dGQjRLVWdVNmdyUEJhQUMwWUZzZ0xuUVhrZ3c2QmljREc0R093QUFBLkRIYUJzQUVZQUxJQVhRQTJBQjZBRXFBTVFBbTRCaWdEUGdIbWdQY0E5NENIQUVsZ00xQWVxQkJzQ0lnRVJ3SWtnUlRBbEVCTFVDZmdGRlFMRGdXcEF4RUJuTURVNEhLQU9uQWRXQTdDQjdFRURBSXpRU0dBbk9CTzhDZ2dGQjRLVWdVNmdyUEJhQUMwWUZzZ0xuUVhrZ3c2QmljREc0R093QUFBIn0=; euconsent-v2=CQX8PMAQX8PMAAHABBENB8FsAP_gAEPgAAiQLmtR_G__bWlr-b73aftkeYxP9_hr7sQxBgbJk24FzLvW_JwXx2E5NAzatqIKmRIAu3TBIQNlHJDURVCgKIgVryDMaEyUoTNKJ6BkiFMRI2NYCFxvm4pjeQCY5vr99lc1mB-N7dr82dzyy6hHn3a5_2S1WJCdIYetDfv8ZBKT-9IEd_x8v4v4_F7pE2-eS1n_pGvp6D9-Yns_dBmx9_baffzPn__rl_e7X_vf_n37v943H77v____f_-7_-C5gAJhoVEEZZECIRKBhBAgAUFYQAUCAIAAEgaICAEwYFOQMAF1hMgBACgAGCAEAAIMAAQAACQAIRABQAQCAACAQKAAMACAICAAgYAAwAWIgEAAIDoGKYEEAgWACRmVQaYEoACQQEtlQgkAwIK4QhFngEECImCgAABAAKAgAAeCwEJJASsSCALiCaAAAgAACiBAgRSNmAIKAzRaA8GT6MjTAMHzBMkpkGQBMEZCSbEJvQmHikKIUEOQGxSzAAAA.f_wACHwAAAAA; g_csrf_token=afda3d121cb1dd15; token=eyJhbGciOiJFUzI1NiJ9.eyJleHAiOiIxNzU4MjAxMzk3IiwidXNlcmlkIjoiMTM2NzM3OSIsImFsZyI6IkVTMjU2In0.01dVP7smiXQb3kF5w4ctYL3xUAKxlTvabfTZ5ax_4LWI7QCaLzr8zTIwtIIptRuGoI0k2v5fohAUqhH1XWfCkw; refresh-token=eyJhbGciOiJFUzI1NiJ9.eyJleHAiOiI0OTEzODc0Njk3IiwicmVmcmVzaCI6Im1QZ0pQVzNtWGJFcHp0UjY5U0VNcyIsImlkX3Rva2VuX2xpZmV0aW1lX2luX21pbiI6IjUiLCJhbGciOiJFUzI1NiJ9.8RYJnlL7EMdmAX39ad-hjXlfy4rUooFkMPpTaYrvejAqjuBctnOICnhag0h76QMubMcO6iKbEemsM73Py6qluA; authenticated=true; sui_1pc=1758201099880A7F122CC3F0EA5BC72963F28BC8441634F08828F3CD; fg_last_seen=2025-09-18; goodbye-ads-seen=1; _gid=GA1.2.521286323.1758201100; ___iat_ses=824DE2000DBD5367; _cc_id=c45850bfe85a0ce01a10b7f76cb69774; panoramaId_expiry=1758805901257; panoramaId=5d2539ad7e9aeb6db1d3abcd5a3a4945a702d74d694b3ea0e7034824ed57ce26; panoramaIdType=panoIndiv; __gads=ID=7d92ca8922f7986f:T=1758201100:RT=1758201100:S=ALNI_MY1OkwZNyAZyL78sGq3KnGfIsoi_w; __gpi=UID=0000128d85b78649:T=1758201100:RT=1758201100:S=ALNI_MYIFJ3uATfvw4osg8xH8Y_C0JF-SQ; __eoi=ID=0b39c46d8009dfb9:T=1758201100:RT=1758201100:S=AA-AfjbebuIyy7aZOvYPtZMHCUzm; FCNEC=%5B%5B%22AKsRol9QZL_K74BeTMzK-Q1sqkBgFivcoKKmwGf3Ef4sKdBYvpTmZlT_0jxzIhxlrIDFoNN6NMxgOe_kjG_jcbLuzmWKNT5xYveO6uKZcagiqu9sY7YAQIw4Mwpm_HXdteF_Wg_nOlKjsm-Y5WW0u2KU_jw2xjezaQ%3D%3D%22%5D%5D; connectId={"ttl":86400000,"lastUsed":1758201104453,"lastSynced":1758201104453}; _ga=GA1.2.187078838.1758201084; _pubcid=686d9d61-f0a4-4817-8c6e-eae366ee6e11; _pubcid_cst=%2BSyiLOMsiA%3D%3D; pbjs-unifiedid=%7B%22TDID%22%3A%2258a51314-914c-4e79-ab52-5a320dd88c3e%22%2C%22TDID_LOOKUP%22%3A%22TRUE%22%2C%22TDID_CREATED_AT%22%3A%222025-08-18T13%3A12%3A39%22%7D; pbjs-unifiedid_cst=%2BSyiLOMsiA%3D%3D; _dc_gtm_UA-67191387-4=1; cto_bundle=XPfo5V9tYncxWHdxMzhBc0IydDhBZ3VDZFNCMHlNUENvN0ZKQjNrUFlDZXI0eGFZWU5QZzdZano0ODRIU1BnRGdyc0UzVVE1N2ZkUmJ2eiUyQjRjRG9Wc0ZHV1A5RG1raFRQbjJRckl0eWFnelhHZG5BbUVZRGtTYVNkeFVsSUxLSSUyRmo1SW9JMVpEOHBmWGQ2OW9EOU4zJTJCV2VScUxnMmdzRXhveDJNVGRCWkQlMkZPbmY1ZyUzRA; cto_bidid=2WoQQV9JNDZ5emZpMTBDZzJBSkxpM0FJaERBYjhRdmYwZGFwd21OSm90VnZPJTJGT3RiWlRQOUhReUF3V2dCVnNaUlFmYUs4TnM3ckttUlpvSDBQMmtGVEliMnB2RDhwVEVGUEJxVGNoWXlTVnhYa1l3TExVOVIzYmZDWVM2bTNzeEU3SXFn; ___iat_vis=824DE2000DBD5367.dd04b3082fb6ee93afc0a2c7d13b7aca.1758201175520.0f1559261bc91c8ae6680dac4a180118.IJROAMJORM.11111111.1-0.dd04b3082fb6ee93afc0a2c7d13b7aca; _ga_KHXQ0540MR=GS2.1.s1758201100$o1$g1$t1758201191$j29$l0$h0; _ga_7PVNCJC9CZ=GS2.1.s1758201083$o1$g1$t1758201191$j43$l0$h0',
}

data = {
    'post': 'players',
    'id': '',
    #'slug': 'noni-madueke',
    #'comments': '0',
}

async def fetch_data():
    async with aiohttp.ClientSession() as session:
        #for i in range(1000, 70000):
        i = 52124
        data['id'] = str(i)
        response = await session.post('https://mister.mundodeportivo.com/ajax/sw/players', cookies=cookies, headers=headers, data=data)
        response_json = await response.json() 
        if not response.status == 200 and response_json:
            logger.error(f"Error fetching page {i}: Status {response.status}, Response: {response_json}")  
        #    continue
        json_file = response_json.get('data', None).get('player', None).get('name', None) 
        if not json_file:
            logger.info(f"No player found for ID {i}")
        #    continue
        json_file = json_file.replace(' ', '_').lower()
        with open(f'players/{json_file}.json', 'w') as f:
            json.dump(response_json, f, indent=4)



if __name__ == "__main__":
    asyncio.run(fetch_data())

