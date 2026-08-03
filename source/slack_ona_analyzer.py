# -*- coding: utf-8 -*-
"""
Slack ONA & Communication Responsiveness Analyzer
Author: Antigravity Automated Analysis Pipeline
Description: Slack Export JSON 데이터셋을 기반으로 조직 네트워크 분석(ONA) 및 응답성 지표를 산출합니다.
"""

import os
import json
import re
import pandas as pd
import networkx as nx

def load_slack_data(export_dir):
    """Slack Export 폴더에서 사용자, 채널, 메시지 데이터를 로드합니다."""
    # 1. 사용자 정보 매핑
    users_file = os.path.join(export_dir, 'users.json')
    users_map = {}
    if os.path.exists(users_file):
        with open(users_file, 'r', encoding='utf-8') as f:
            users_data = json.load(f)
            for u in users_data:
                users_map[u['id']] = u.get('real_name') or u.get('name') or u['id']
                
    # 2. 채널 정보 매핑
    channels_file = os.path.join(export_dir, 'channels.json')
    channels_map = {}
    if os.path.exists(channels_file):
        with open(channels_file, 'r', encoding='utf-8') as f:
            channels_data = json.load(f)
            for c in channels_data:
                channels_map[c['id']] = c['name']

    # 3. 채널별 일자별 메시지 파싱
    messages = []
    for root, dirs, files in os.walk(export_dir):
        channel_name = os.path.basename(root)
        for file in files:
            if file.endswith('.json') and file not in ['users.json', 'channels.json', 'integration_logs.json', 'lists.json', 'canvases.json']:
                file_path = os.path.join(root, file)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        day_msgs = json.load(f)
                        for m in day_msgs:
                            if m.get('type') == 'message' and 'subtype' not in m:
                                m['channel'] = channel_name
                                messages.append(m)
                except Exception as e:
                    print(f"Error reading {file_path}: {e}")
                    
    df_msgs = pd.DataFrame(messages)
    return users_map, channels_map, df_msgs

def analyze_responsiveness_and_ona(users_map, df_msgs):
    """응답시간(FRT) 및 조직 네트워크 분석(ONA) 수행"""
    df_msgs['datetime'] = pd.to_datetime(df_msgs['ts'].astype(float), unit='s')
    
    # 멘션 파싱 (<@Uxxxx> 형식)
    mention_pattern = re.compile(r'<@(U[A-Z0-9]+)>')
    
    edges = []
    response_times = []
    
    # Thread 기반 응답분석
    threads = df_msgs.groupby('thread_ts')
    
    for thread_ts, group in threads:
        group_sorted = group.sort_values('ts')
        parent_msg = group_sorted.iloc[0]
        parent_user = parent_msg['user']
        parent_time = parent_msg['datetime']
        
        # 멘션 대상 추출
        mentions = mention_pattern.findall(parent_msg.get('text', ''))
        
        # 답글 분석
        replies = group_sorted.iloc[1:]
        if len(replies) > 0:
            first_reply = replies.iloc[0]
            reply_user = first_reply['user']
            reply_time = first_reply['datetime']
            frt_minutes = (reply_time - parent_time).total_seconds() / 60.0
            
            response_times.append({
                'thread_ts': thread_ts,
                'parent_user': parent_user,
                'reply_user': reply_user,
                'frt_minutes': frt_minutes,
                'channel': parent_msg.get('channel')
            })
            
            # 네트워크 에지 (답글 작성자 -> 부모 작성자)
            for idx, r in replies.iterrows():
                if r['user'] != parent_user:
                    edges.append((r['user'], parent_user, 'reply'))
                    
        # 멘션 기반 네트워크 에지 (발신자 -> 멘션수신자)
        for m_user in mentions:
            if m_user != parent_user:
                edges.append((parent_user, m_user, 'mention'))
                
    # 1. 평균 응답시간 집계 (분 단위)
    df_resp = pd.DataFrame(response_times)
    if not df_resp.empty:
        avg_frt = df_resp.groupby('reply_user')['frt_minutes'].agg(['count', 'mean', 'median']).reset_index()
        avg_frt['user_name'] = avg_frt['reply_user'].map(users_map)
        avg_frt = avg_frt.rename(columns={'count': '답글_건수', 'mean': '평균_응답시간_분', 'median': '중앙_응답시간_분'})
    else:
        avg_frt = pd.DataFrame()
        
    # 2. NetworkX 그래프 생성 및 지표 산출
    G = nx.DiGraph()
    for src, dst, etype in edges:
        if G.has_edge(src, dst):
            G[src][dst]['weight'] += 1
        else:
            G.add_edge(src, dst, weight=1)
            
    # 중심성 지표
    in_degree = nx.in_degree_centrality(G)
    out_degree = nx.out_degree_centrality(G)
    betweenness = nx.betweenness_centrality(G)
    pagerank = nx.pagerank(G) if len(G) > 0 else {}
    
    ona_metrics = []
    all_nodes = set(users_map.keys()).union(set(G.nodes()))
    for u in all_nodes:
        if u in users_map:
            ona_metrics.append({
                'user_id': u,
                'user_name': users_map.get(u, u),
                'in_degree (영향력/질문수신)': round(in_degree.get(u, 0), 4),
                'out_degree (발신/답변활동)': round(out_degree.get(u, 0), 4),
                'betweenness (가교역할)': round(betweenness.get(u, 0), 4),
                'pagerank (핵심허브지수)': round(pagerank.get(u, 0), 4)
            })
            
    df_ona = pd.DataFrame(ona_metrics).sort_values(by='pagerank (핵심허브지수)', ascending=False)
    
    return avg_frt, df_ona, G

if __name__ == "__main__":
    export_directory = "./slack_export" # 슬랙 내보내기 폴더 경로
    if os.path.exists(export_directory):
        u_map, c_map, df_m = load_slack_data(export_directory)
        df_frt, df_ona, graph = analyze_responsiveness_and_ona(u_map, df_m)
        print("=== [사용자별 응답시간 (분)] ===")
        print(df_frt.to_string(index=False))
        print("\n=== [조직 네트워크 분석 (ONA) 지표] ===")
        print(df_ona.to_string(index=False))
