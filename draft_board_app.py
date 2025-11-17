import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from PIL import Image
import re
from io import StringIO

st.set_page_config(page_title="Draft Board Analyzer", layout="wide", page_icon="🏈")

# Custom CSS
st.markdown("""
<style>
    .stMetric {
        background-color: #f0f2f6;
        padding: 10px;
        border-radius: 5px;
    }
    .position-badge {
        padding: 4px 8px;
        border-radius: 4px;
        font-weight: bold;
        font-size: 12px;
    }
    .qb-badge { background-color: #ff4444; color: white; }
    .rb-badge { background-color: #44ff44; color: black; }
    .wr-badge { background-color: #4444ff; color: white; }
    .te-badge { background-color: #ffff44; color: black; }
    .flex-badge { background-color: #ff44ff; color: white; }
</style>
""", unsafe_allow_html=True)

# Title
st.title("🏈 Fantasy Football Draft Board Analyzer")
st.markdown("Analyze your 12-person draft board with detailed insights and visualizations.")

# Sidebar
with st.sidebar:
    st.header("📤 Upload Draft Data")
    
    upload_method = st.radio(
        "Choose input method:",
        ["Single Draft (CSV)", "Multiple Drafts (Ownership Analysis)", "Sample Data"]
    )
    
    uploaded_files = []
    
    if upload_method == "Single Draft (CSV)":
        st.markdown("""
        **CSV Format Required:**
        - Columns: `Team`, `Round`, `Player`, `Position`, `NFL_Team`, `Overall_Pick`
        - Or: Just paste your draft data!
        """)
        uploaded_file = st.file_uploader("Choose a CSV file", type=['csv'])
        if uploaded_file:
            uploaded_files = [uploaded_file]
        
    elif upload_method == "Multiple Drafts (Ownership Analysis)":
        st.markdown("""
        **Upload multiple draft CSVs to analyze:**
        - Player ownership % across drafts
        - Position trends
        - ADP (Average Draft Position)
        - Leverage opportunities
        """)
        uploaded_files = st.file_uploader(
            "Choose CSV files", 
            type=['csv'], 
            accept_multiple_files=True
        )
        if uploaded_files:
            st.success(f"✅ {len(uploaded_files)} drafts uploaded")
        
    else:  # Sample Data
        st.info("Using sample data for demonstration")
    
    st.markdown("---")
    st.markdown("### ⚙️ Settings")
    show_nfl_teams = st.checkbox("Show NFL Teams", value=True)
    color_by_position = st.checkbox("Color by Position", value=True)
    
    if upload_method == "Multiple Drafts (Ownership Analysis)":
        min_ownership = st.slider("Min Ownership % to Display", 0, 100, 0, 5)
    else:
        min_ownership = 0

def create_sample_data():
    """Create sample draft data based on the uploaded image format"""
    data = {
        'Team': ['LEE121503', 'CGEEEEE', 'DABK', 'HOTSIZAUCE', 'KREAR72', 'PATMOORE967',
                 'PATRICKBARN...', 'KURUC711', 'ECOXER10', 'SCHWEC03', 'RAZOR33', 'MIKEC6212'] * 6,
        'Round': [1]*12 + [2]*12 + [3]*12 + [4]*12 + [5]*12 + [6]*12,
        'Player': [
            # Round 1
            'Christian McCaffrey', 'Puka Nacua', 'Bijan Robinson', 'Jaxon Smith-Njigba', 
            "Ja'Marr Chase", 'Josh Jacobs', 'Justin Jefferson', 'Drake London',
            'Trey McBride', 'Jaylen Warren', 'Josh Allen', 'Rico Dowdle',
            # Round 2  
            'Chase Brown', 'Ladd McConkey', 'Lamar Jackson', 'Derrick Henry',
            'Davante Adams', 'James Cook', 'George Kittle', 'Kyren Williams',
            'DK Metcalf', 'Emeka Egbuka', 'Nico Collins', 'Rashee Rice',
            # Round 3
            'Rome Odunze', 'Quinshon Judkins', 'Zay Flowers', 'Tee Higgins',
            'Travis Etienne Jr.', 'Jordan Addison', 'Kimani Vidal', 'Marvin Harrison',
            'Aaron Jones', 'Tetairoa McMillan', 'Quentin Johnston', 'Rachaad White',
            # Round 4
            'Jauan Jennings', 'Matthew Stafford', 'Keenan Allen', 'Travis Kelce',
            'Bucky Irving', 'Courtland Sutton', 'Khalil Shakir', 'Justin Herbert',
            'RJ Harvey', "D'Andre Swift", 'Woody Marks', 'Patrick Mahomes',
            # Round 5
            'Caleb Williams', 'Romeo Doubs', 'Xavier Worthy', "Wan'Dale Robinson",
            'Baker Mayfield', 'Cade Otton', 'Tyrone Tracy', 'Dalton Schultz',
            'Joe Flacco', 'T.J. Hockenson', 'Kenneth Walker III', 'Kyle Pitts',
            # Round 6
            'Oronde Gadsden', 'Harold Fannin', 'Colston Loveland', 'Sam Darnold',
            'Dalton Kincaid', 'Bo Nix', 'Brock Purdy', 'Tez Johnson',
            'Brian Thomas', 'J.J. McCarthy', 'Evan Engram', 'Troy Franklin'
        ],
        'Position': [
            # Round 1
            'RB', 'WR', 'RB', 'WR', 'WR', 'RB', 'WR', 'WR', 'TE', 'RB', 'QB', 'RB',
            # Round 2
            'RB', 'WR', 'QB', 'RB', 'WR', 'RB', 'TE', 'RB', 'WR', 'WR', 'WR', 'WR',
            # Round 3
            'WR', 'RB', 'WR', 'WR', 'RB', 'WR', 'RB', 'WR', 'RB', 'WR', 'WR', 'RB',
            # Round 4
            'WR', 'QB', 'WR', 'TE', 'RB', 'WR', 'WR', 'QB', 'RB', 'RB', 'RB', 'QB',
            # Round 5
            'QB', 'WR', 'WR', 'WR', 'QB', 'TE', 'RB', 'TE', 'QB', 'TE', 'RB', 'TE',
            # Round 6
            'TE', 'TE', 'TE', 'QB', 'TE', 'QB', 'QB', 'WR', 'WR', 'QB', 'TE', 'WR'
        ]
    }
    
    df = pd.DataFrame(data)
    
    # Calculate overall pick (snake draft)
    overall_picks = []
    for round_num in range(1, 7):
        round_df = df[df['Round'] == round_num]
        if round_num % 2 == 1:  # Odd rounds go 1-12
            picks = list(range((round_num-1)*12 + 1, round_num*12 + 1))
        else:  # Even rounds go 12-1 (snake)
            picks = list(range(round_num*12, (round_num-1)*12, -1))
        overall_picks.extend(picks)
    
    df['Overall_Pick'] = overall_picks
    
    return df

def load_csv_data(file):
    """Load draft data from CSV"""
    df = pd.read_csv(file)
    
    # Standardize column names
    column_mapping = {
        'team': 'Team',
        'round': 'Round', 
        'player': 'Player',
        'position': 'Position',
        'pos': 'Position',
        'nfl_team': 'NFL_Team',
        'overall_pick': 'Overall_Pick',
        'pick': 'Overall_Pick'
    }
    
    df = df.rename(columns=lambda x: column_mapping.get(x.lower(), x))
    
    required_cols = ['Team', 'Round', 'Player', 'Position']
    if not all(col in df.columns for col in required_cols):
        st.error(f"CSV must contain columns: {', '.join(required_cols)}")
        return None
    
    # Calculate overall pick if not provided
    if 'Overall_Pick' not in df.columns:
        df['Overall_Pick'] = range(1, len(df) + 1)
    
    return df

def calculate_ownership_stats(draft_dfs):
    """Calculate ownership statistics across multiple drafts"""
    
    # Combine all drafts with draft ID
    all_players = []
    
    for idx, df in enumerate(draft_dfs):
        df_copy = df.copy()
        df_copy['Draft_ID'] = idx + 1
        all_players.append(df_copy)
    
    combined_df = pd.concat(all_players, ignore_index=True)
    
    # Calculate ownership metrics
    total_drafts = len(draft_dfs)
    
    ownership_stats = []
    
    for player in combined_df['Player'].unique():
        player_data = combined_df[combined_df['Player'] == player]
        
        drafts_in = player_data['Draft_ID'].nunique()
        ownership_pct = (drafts_in / total_drafts) * 100
        
        # Get position (should be consistent)
        position = player_data['Position'].mode()[0] if len(player_data) > 0 else 'UNKNOWN'
        
        # Calculate ADP (Average Draft Position)
        adp = player_data['Overall_Pick'].mean()
        
        # Get range of picks
        min_pick = player_data['Overall_Pick'].min()
        max_pick = player_data['Overall_Pick'].max()
        
        # NFL Team (most common if varies)
        nfl_team = None
        if 'NFL_Team' in player_data.columns:
            nfl_team = player_data['NFL_Team'].mode()[0] if len(player_data) > 0 else None
        
        ownership_stats.append({
            'Player': player,
            'Position': position,
            'NFL_Team': nfl_team,
            'Drafts_Drafted_In': drafts_in,
            'Total_Drafts': total_drafts,
            'Ownership_Pct': ownership_pct,
            'ADP': adp,
            'Min_Pick': min_pick,
            'Max_Pick': max_pick,
            'Pick_Range': max_pick - min_pick
        })
    
    ownership_df = pd.DataFrame(ownership_stats)
    ownership_df = ownership_df.sort_values('Ownership_Pct', ascending=False)
    
    return ownership_df, combined_df

def create_ownership_visualizations(ownership_df, min_ownership=0):
    """Create ownership analysis visualizations"""
    
    # Filter by minimum ownership
    filtered_df = ownership_df[ownership_df['Ownership_Pct'] >= min_ownership].copy()
    
    st.header("📊 Ownership Analysis Across Drafts")
    
    # Summary metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Unique Players", len(ownership_df))
    with col2:
        st.metric("100% Owned", len(ownership_df[ownership_df['Ownership_Pct'] == 100]))
    with col3:
        avg_ownership = ownership_df['Ownership_Pct'].mean()
        st.metric("Avg Ownership", f"{avg_ownership:.1f}%")
    with col4:
        total_drafts = ownership_df['Total_Drafts'].iloc[0]
        st.metric("Drafts Analyzed", total_drafts)
    
    st.markdown("---")
    
    # Create tabs for ownership analysis
    tab1, tab2, tab3, tab4 = st.tabs([
        "🎯 Top Owned Players",
        "💎 Hidden Gems",
        "📈 Position Ownership",
        "🎲 ADP Analysis"
    ])
    
    with tab1:
        st.subheader("Most Frequently Drafted Players")
        
        # Show top 30 players by ownership
        top_owned = filtered_df.nlargest(30, 'Ownership_Pct')
        
        # Create ownership bar chart
        fig = px.bar(
            top_owned,
            x='Player',
            y='Ownership_Pct',
            color='Position',
            title=f"Top 30 Players by Ownership % (Min: {min_ownership}%)",
            labels={'Ownership_Pct': 'Ownership %'},
            hover_data=['ADP', 'Drafts_Drafted_In', 'Total_Drafts'],
            color_discrete_map={
                'QB': '#ff4444',
                'RB': '#44ff44',
                'WR': '#4444ff',
                'TE': '#ffff44',
                'FLEX': '#ff44ff'
            }
        )
        fig.update_layout(xaxis_tickangle=-45, height=500)
        st.plotly_chart(fig, use_container_width=True)
        
        # Show detailed table
        st.markdown("### Detailed Ownership Table")
        
        display_cols = ['Player', 'Position', 'Ownership_Pct', 'ADP', 'Min_Pick', 'Max_Pick', 'Drafts_Drafted_In']
        if 'NFL_Team' in top_owned.columns:
            display_cols.insert(2, 'NFL_Team')
        
        st.dataframe(
            top_owned[display_cols].round(2),
            use_container_width=True,
            hide_index=True,
            column_config={
                "Ownership_Pct": st.column_config.NumberColumn("Ownership %", format="%.1f%%"),
                "ADP": st.column_config.NumberColumn("ADP", format="%.1f"),
                "Min_Pick": st.column_config.NumberColumn("Earliest Pick"),
                "Max_Pick": st.column_config.NumberColumn("Latest Pick"),
                "Drafts_Drafted_In": st.column_config.NumberColumn("Times Drafted")
            }
        )
    
    with tab2:
        st.subheader("Hidden Gems & Leverage Opportunities")
        st.markdown("Players with low ownership but high draft position (potential undervalued)")
        
        # Find players with ownership < 50% but ADP in top 50%
        median_adp = ownership_df['ADP'].median()
        hidden_gems = ownership_df[
            (ownership_df['Ownership_Pct'] < 50) & 
            (ownership_df['ADP'] < median_adp)
        ].sort_values('ADP')
        
        if len(hidden_gems) > 0:
            # Scatter plot of ADP vs Ownership
            fig = px.scatter(
                hidden_gems,
                x='ADP',
                y='Ownership_Pct',
                color='Position',
                size='Pick_Range',
                hover_data=['Player', 'Min_Pick', 'Max_Pick'],
                title="Hidden Gems: Low Ownership, High Draft Position",
                labels={'ADP': 'Average Draft Position', 'Ownership_Pct': 'Ownership %'},
                color_discrete_map={
                    'QB': '#ff4444',
                    'RB': '#44ff44',
                    'WR': '#4444ff',
                    'TE': '#ffff44',
                    'FLEX': '#ff44ff'
                }
            )
            fig.update_layout(height=500)
            st.plotly_chart(fig, use_container_width=True)
            
            # Show table
            st.markdown("### Low Ownership Players Drafted Early")
            display_cols = ['Player', 'Position', 'Ownership_Pct', 'ADP', 'Drafts_Drafted_In']
            if 'NFL_Team' in hidden_gems.columns:
                display_cols.insert(2, 'NFL_Team')
            
            st.dataframe(
                hidden_gems[display_cols].head(20).round(2),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Ownership_Pct": st.column_config.NumberColumn("Ownership %", format="%.1f%%"),
                    "ADP": st.column_config.NumberColumn("ADP", format="%.1f")
                }
            )
        else:
            st.info("No hidden gems found with current criteria")
    
    with tab3:
        st.subheader("Ownership by Position")
        
        # Position ownership distribution
        pos_ownership = ownership_df.groupby('Position').agg({
            'Ownership_Pct': 'mean',
            'Player': 'count',
            'ADP': 'mean'
        }).round(2)
        pos_ownership.columns = ['Avg_Ownership_Pct', 'Player_Count', 'Avg_ADP']
        pos_ownership = pos_ownership.reset_index()
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Bar chart of average ownership by position
            fig = px.bar(
                pos_ownership,
                x='Position',
                y='Avg_Ownership_Pct',
                title="Average Ownership % by Position",
                color='Position',
                color_discrete_map={
                    'QB': '#ff4444',
                    'RB': '#44ff44',
                    'WR': '#4444ff',
                    'TE': '#ffff44',
                    'FLEX': '#ff44ff'
                }
            )
            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Player count by position
            fig = px.bar(
                pos_ownership,
                x='Position',
                y='Player_Count',
                title="Number of Players by Position",
                color='Position',
                color_discrete_map={
                    'QB': '#ff4444',
                    'RB': '#44ff44',
                    'WR': '#4444ff',
                    'TE': '#ffff44',
                    'FLEX': '#ff44ff'
                }
            )
            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
        
        # Ownership tiers by position
        st.markdown("### Ownership Tiers by Position")
        
        for position in ['QB', 'RB', 'WR', 'TE', 'FLEX']:
            pos_df = ownership_df[ownership_df['Position'] == position]
            if len(pos_df) > 0:
                with st.expander(f"{position} - {len(pos_df)} players"):
                    # Create tiers
                    high_own = len(pos_df[pos_df['Ownership_Pct'] >= 75])
                    med_own = len(pos_df[(pos_df['Ownership_Pct'] >= 25) & (pos_df['Ownership_Pct'] < 75)])
                    low_own = len(pos_df[pos_df['Ownership_Pct'] < 25])
                    
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("High (75%+)", high_own)
                    with col2:
                        st.metric("Medium (25-75%)", med_own)
                    with col3:
                        st.metric("Low (<25%)", low_own)
                    
                    # Show top 10 by ownership
                    top_pos = pos_df.nlargest(10, 'Ownership_Pct')[['Player', 'Ownership_Pct', 'ADP']].round(2)
                    st.dataframe(top_pos, use_container_width=True, hide_index=True)
    
    with tab4:
        st.subheader("ADP (Average Draft Position) Analysis")
        
        # ADP distribution
        fig = px.histogram(
            filtered_df,
            x='ADP',
            color='Position',
            title="ADP Distribution by Position",
            nbins=30,
            color_discrete_map={
                'QB': '#ff4444',
                'RB': '#44ff44',
                'WR': '#4444ff',
                'TE': '#ffff44',
                'FLEX': '#ff44ff'
            }
        )
        st.plotly_chart(fig, use_container_width=True)
        
        # ADP vs Ownership scatter
        st.markdown("### ADP vs Ownership %")
        
        fig = px.scatter(
            filtered_df,
            x='ADP',
            y='Ownership_Pct',
            color='Position',
            size='Pick_Range',
            hover_data=['Player'],
            title="Relationship Between ADP and Ownership",
            labels={'ADP': 'Average Draft Position', 'Ownership_Pct': 'Ownership %'},
            color_discrete_map={
                'QB': '#ff4444',
                'RB': '#44ff44',
                'WR': '#4444ff',
                'TE': '#ffff44',
                'FLEX': '#ff44ff'
            }
        )
        st.plotly_chart(fig, use_container_width=True)
        
        # Position ADP comparison
        st.markdown("### Position ADP Ranges")
        
        for position in ['QB', 'RB', 'WR', 'TE', 'FLEX']:
            pos_df = ownership_df[ownership_df['Position'] == position]
            if len(pos_df) > 0:
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric(f"{position} Earliest", f"#{pos_df['ADP'].min():.1f}")
                with col2:
                    st.metric(f"{position} Latest", f"#{pos_df['ADP'].max():.1f}")
                with col3:
                    st.metric(f"{position} Avg", f"#{pos_df['ADP'].mean():.1f}")
                with col4:
                    st.metric(f"{position} Players", len(pos_df))
    
    return ownership_df

def display_team_roster(df, team_name, show_nfl_teams):
    """Display a formatted roster for a team"""
    team_df = df[df['Team'] == team_name].sort_values('Round')
    
    if team_df.empty:
        st.warning(f"No data found for {team_name}")
        return
    
    st.subheader(f"📋 {team_name} Roster")
    
    # Position requirements
    requirements = {'QB': 1, 'RB': 1, 'WR': 2, 'TE': 1, 'FLEX': 1}
    position_counts = team_df['Position'].value_counts().to_dict()
    
    # Check roster composition
    col1, col2, col3, col4, col5, col6 = st.columns(6)
    cols = [col1, col2, col3, col4, col5, col6]
    
    for idx, (pos, required) in enumerate(requirements.items()):
        actual = position_counts.get(pos, 0)
        with cols[idx]:
            if actual >= required:
                st.metric(pos, f"{actual}/{required}", delta="✓", delta_color="normal")
            else:
                st.metric(pos, f"{actual}/{required}", delta="!", delta_color="inverse")
    
    st.markdown("---")
    
    # Display picks
    for _, row in team_df.iterrows():
        col1, col2, col3, col4 = st.columns([1, 3, 1.5, 1])
        
        with col1:
            st.markdown(f"**Rd {row['Round']}**")
            st.caption(f"Pick #{row['Overall_Pick']}")
        
        with col2:
            st.markdown(f"### {row['Player']}")
        
        with col3:
            # Position badge with color
            position_colors = {
                'QB': '#ff4444',
                'RB': '#44ff44',
                'WR': '#4444ff',
                'TE': '#ffff44',
                'FLEX': '#ff44ff'
            }
            color = position_colors.get(row['Position'], '#cccccc')
            st.markdown(
                f'<span style="background-color: {color}; color: {"black" if row["Position"] in ["RB", "TE"] else "white"}; '
                f'padding: 4px 12px; border-radius: 4px; font-weight: bold;">{row["Position"]}</span>',
                unsafe_allow_html=True
            )
        
        with col4:
            if show_nfl_teams and 'NFL_Team' in row and pd.notna(row['NFL_Team']):
                st.caption(f"🏈 {row['NFL_Team']}")

def create_position_distribution_chart(df):
    """Create position distribution visualizations"""
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Overall position counts
        pos_counts = df['Position'].value_counts().reset_index()
        pos_counts.columns = ['Position', 'Count']
        
        fig = px.bar(
            pos_counts,
            x='Position',
            y='Count',
            title="Total Players by Position",
            color='Position',
            color_discrete_map={
                'QB': '#ff4444',
                'RB': '#44ff44',
                'WR': '#4444ff',
                'TE': '#ffff44',
                'FLEX': '#ff44ff'
            }
        )
        fig.update_layout(showlegend=False, height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Position by round
        pos_by_round = df.groupby(['Round', 'Position']).size().reset_index(name='Count')
        
        fig = px.bar(
            pos_by_round,
            x='Round',
            y='Count',
            color='Position',
            title="Position Selection by Round",
            barmode='stack',
            color_discrete_map={
                'QB': '#ff4444',
                'RB': '#44ff44',
                'WR': '#4444ff',
                'TE': '#ffff44',
                'FLEX': '#ff44ff'
            }
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)

def create_draft_flow_visualization(df):
    """Create a visual draft board"""
    
    teams = df['Team'].unique()
    rounds = sorted(df['Round'].unique())
    
    # Create hover text
    df['hover_text'] = df.apply(
        lambda row: f"{row['Player']}<br>{row['Position']}<br>Pick #{row['Overall_Pick']}", 
        axis=1
    )
    
    # Create position-based color mapping
    position_colors = {
        'QB': 0,
        'RB': 1,
        'WR': 2,
        'TE': 3,
        'FLEX': 4
    }
    df['color_code'] = df['Position'].map(position_colors)
    
    # Pivot for heatmap
    draft_grid = df.pivot_table(
        index='Round',
        columns='Team',
        values='color_code',
        aggfunc='first'
    )
    
    hover_grid = df.pivot_table(
        index='Round',
        columns='Team',
        values='hover_text',
        aggfunc='first'
    )
    
    fig = go.Figure(data=go.Heatmap(
        z=draft_grid.values,
        x=draft_grid.columns,
        y=draft_grid.index,
        text=hover_grid.values,
        hovertemplate='%{text}<extra></extra>',
        colorscale=[
            [0, '#ff4444'],    # QB
            [0.25, '#44ff44'],  # RB  
            [0.5, '#4444ff'],   # WR
            [0.75, '#ffff44'],  # TE
            [1, '#ff44ff']      # FLEX
        ],
        showscale=False
    ))
    
    fig.update_layout(
        title="Draft Board - Position Heatmap",
        xaxis_title="Team",
        yaxis_title="Round",
        height=400,
        xaxis={'side': 'top'}
    )
    
    st.plotly_chart(fig, use_container_width=True)

def create_pick_timeline(df):
    """Show when each position was drafted"""
    
    fig = px.scatter(
        df,
        x='Overall_Pick',
        y='Position',
        color='Team',
        hover_data=['Player', 'Round'],
        title="Draft Pick Timeline by Position",
        size_max=10
    )
    
    fig.update_traces(marker=dict(size=12))
    fig.update_layout(height=400)
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Position timing stats
    st.subheader("Position Draft Timing")
    
    cols = st.columns(5)
    positions = ['QB', 'RB', 'WR', 'TE', 'FLEX']
    
    for idx, pos in enumerate(positions):
        pos_df = df[df['Position'] == pos]
        if not pos_df.empty:
            with cols[idx]:
                st.metric(
                    f"{pos} First",
                    f"#{pos_df['Overall_Pick'].min()}"
                )
                st.metric(
                    f"{pos} Last",
                    f"#{pos_df['Overall_Pick'].max()}"
                )
                st.metric(
                    f"{pos} Avg",
                    f"#{pos_df['Overall_Pick'].mean():.1f}"
                )

def create_team_comparison(df):
    """Compare all teams' roster composition"""
    
    teams = df['Team'].unique()
    
    comparison_data = []
    for team in teams:
        team_df = df[df['Team'] == team]
        pos_counts = team_df['Position'].value_counts()
        
        comparison_data.append({
            'Team': team,
            'QB': pos_counts.get('QB', 0),
            'RB': pos_counts.get('RB', 0),
            'WR': pos_counts.get('WR', 0),
            'TE': pos_counts.get('TE', 0),
            'FLEX': pos_counts.get('FLEX', 0),
            'Total': len(team_df)
        })
    
    comparison_df = pd.DataFrame(comparison_data)
    
    st.dataframe(
        comparison_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Team": st.column_config.TextColumn("Team", width="medium"),
            "QB": st.column_config.NumberColumn("QB", help="Quarterbacks"),
            "RB": st.column_config.NumberColumn("RB", help="Running Backs"),
            "WR": st.column_config.NumberColumn("WR", help="Wide Receivers"),
            "TE": st.column_config.NumberColumn("TE", help="Tight Ends"),
            "FLEX": st.column_config.NumberColumn("FLEX", help="Flex"),
            "Total": st.column_config.NumberColumn("Total Picks"),
        }
    )
    
    # Grouped bar chart
    fig = go.Figure()
    
    positions = ['QB', 'RB', 'WR', 'TE', 'FLEX']
    colors = ['#ff4444', '#44ff44', '#4444ff', '#ffff44', '#ff44ff']
    
    for pos, color in zip(positions, colors):
        fig.add_trace(go.Bar(
            name=pos,
            x=comparison_df['Team'],
            y=comparison_df[pos],
            marker_color=color
        ))
    
    fig.update_layout(
        title="Team Roster Composition Comparison",
        barmode='group',
        height=500,
        xaxis_tickangle=-45
    )
    
    st.plotly_chart(fig, use_container_width=True)

# Main App Logic
if upload_method == "Sample Data":
    df = create_sample_data()
    st.success("✅ Sample data loaded!")
    mode = "single"
    
elif upload_method == "Single Draft (CSV)" and len(uploaded_files) > 0:
    df = load_csv_data(uploaded_files[0])
    if df is not None:
        st.success("✅ CSV loaded successfully!")
        mode = "single"
    else:
        st.stop()
        
elif upload_method == "Multiple Drafts (Ownership Analysis)" and len(uploaded_files) > 0:
    # Load all drafts
    draft_dfs = []
    failed_files = []
    
    for uploaded_file in uploaded_files:
        temp_df = load_csv_data(uploaded_file)
        if temp_df is not None:
            draft_dfs.append(temp_df)
        else:
            failed_files.append(uploaded_file.name)
    
    if len(draft_dfs) > 0:
        st.success(f"✅ Successfully loaded {len(draft_dfs)} drafts!")
        if failed_files:
            st.warning(f"⚠️ Failed to load: {', '.join(failed_files)}")
        mode = "multiple"
        df = draft_dfs[0]  # For reference
    else:
        st.error("❌ No valid draft files loaded")
        st.stop()
else:
    st.info("👈 Please select an input method and upload your data to begin analysis.")
    st.stop()

# Analytics Dashboard
if mode == "single" and 'df' in locals() and df is not None and not df.empty:
    
    # Summary metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Picks", len(df))
    with col2:
        st.metric("Teams", df['Team'].nunique())
    with col3:
        st.metric("Rounds", df['Round'].max())
    with col4:
        st.metric("Positions", df['Position'].nunique())
    
    st.markdown("---")
    
    # Create tabs for different views
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📋 Team Rosters",
        "📊 Position Analysis", 
        "🎯 Draft Flow",
        "📈 Pick Timeline",
        "⚖️ Team Comparison"
    ])
    
    with tab1:
        team_select = st.selectbox(
            "Select Team to View Roster",
            options=sorted(df['Team'].unique()),
            key="team_roster_select"
        )
        display_team_roster(df, team_select, show_nfl_teams)
    
    with tab2:
        create_position_distribution_chart(df)
        
        st.markdown("---")
        
        # Detailed position stats
        st.subheader("Position Statistics")
        for pos in ['QB', 'RB', 'WR', 'TE', 'FLEX']:
            pos_df = df[df['Position'] == pos]
            if not pos_df.empty:
                with st.expander(f"{pos} Details ({len(pos_df)} picks)"):
                    st.dataframe(
                        pos_df[['Round', 'Player', 'Team', 'Overall_Pick']].sort_values('Overall_Pick'),
                        use_container_width=True,
                        hide_index=True
                    )
    
    with tab3:
        create_draft_flow_visualization(df)
        
        st.markdown("---")
        st.subheader("Complete Draft Board")
        
        # Show full draft board as table
        draft_table = df.pivot_table(
            index='Round',
            columns='Team',
            values='Player',
            aggfunc='first'
        )
        
        st.dataframe(draft_table, use_container_width=True, height=400)
    
    with tab4:
        create_pick_timeline(df)
    
    with tab5:
        create_team_comparison(df)
    
    # Export section
    st.markdown("---")
    st.subheader("📥 Export Data")
    
    col1, col2 = st.columns(2)
    
    with col1:
        csv = df.to_csv(index=False)
        st.download_button(
            label="Download as CSV",
            data=csv,
            file_name="draft_board_export.csv",
            mime="text/csv",
            use_container_width=True
        )
    
    with col2:
        # Create Excel file in memory
        from io import BytesIO
        buffer = BytesIO()
        with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Draft Board')
        
        st.download_button(
            label="Download as Excel",
            data=buffer.getvalue(),
            file_name="draft_board_export.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )

elif mode == "multiple" and 'draft_dfs' in locals() and len(draft_dfs) > 0:
    
    # Calculate ownership statistics
    with st.spinner("Calculating ownership statistics across all drafts..."):
        ownership_df, combined_df = calculate_ownership_stats(draft_dfs)
    
    # Display ownership visualizations
    create_ownership_visualizations(ownership_df, min_ownership)
    
    # Additional comparison section
    st.markdown("---")
    st.header("📋 Individual Draft Comparison")
    
    # Select which draft to view
    draft_names = [f"Draft {i+1}" for i in range(len(draft_dfs))]
    selected_draft_idx = st.selectbox(
        "Select a draft to view in detail",
        range(len(draft_dfs)),
        format_func=lambda x: draft_names[x]
    )
    
    selected_df = draft_dfs[selected_draft_idx]
    
    st.subheader(f"Viewing: {draft_names[selected_draft_idx]}")
    
    # Create compact tabs for individual draft
    tab1, tab2, tab3 = st.tabs([
        "Team Rosters",
        "Draft Board",
        "Pick Timeline"
    ])
    
    with tab1:
        team_select = st.selectbox(
            "Select Team",
            options=sorted(selected_df['Team'].unique()),
            key=f"team_select_draft_{selected_draft_idx}"
        )
        display_team_roster(selected_df, team_select, show_nfl_teams)
    
    with tab2:
        # Show draft board
        draft_table = selected_df.pivot_table(
            index='Round',
            columns='Team',
            values='Player',
            aggfunc='first'
        )
        st.dataframe(draft_table, use_container_width=True, height=400)
    
    with tab3:
        create_pick_timeline(selected_df)
    
    # Export section for ownership data
    st.markdown("---")
    st.subheader("📥 Export Ownership Data")
    
    col1, col2 = st.columns(2)
    
    with col1:
        csv = ownership_df.to_csv(index=False)
        st.download_button(
            label="Download Ownership Stats (CSV)",
            data=csv,
            file_name="ownership_analysis.csv",
            mime="text/csv",
            use_container_width=True
        )
    
    with col2:
        # Create Excel file in memory
        buffer = BytesIO()
        with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
            ownership_df.to_excel(writer, index=False, sheet_name='Ownership Stats')
            combined_df.to_excel(writer, index=False, sheet_name='All Drafts Combined')
        
        st.download_button(
            label="Download Full Analysis (Excel)",
            data=buffer.getvalue(),
            file_name="ownership_analysis.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )
