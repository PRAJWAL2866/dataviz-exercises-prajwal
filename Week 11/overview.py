# Monitor: "How is the business performing?"
# Squiggle level 1: the KPIs say WHAT happened; the tabs are SIDEWAYS views
# (when? who?) at the same level of detail

# Monitor: "How is the business performing?"

import calendar
import streamlit as st
import plotly.express as px
from utils import load_data, kpis

df = load_data()

latest = df['order_year'].max()
this_year = df[df['order_year'] == latest]
last_year = df[df['order_year'] == latest - 1]

now, before = kpis(this_year), kpis(last_year)

st.title('How is the business performing?')
st.caption(f'Superstore orders, {latest} compared with {latest - 1}. '
           f'The small charts in the cards show {latest} month by month.')

# KPI band

monthly = this_year.groupby('order_month').agg(
    sales=('sales', 'sum'),
    profit=('profit', 'sum'),
    orders=('order_id', 'nunique')
)

monthly['margin'] = monthly['profit'] / monthly['sales']

growth = {k: now[k] / before[k] - 1
          for k in ['sales', 'profit', 'orders']}

margin_change = (now['margin'] - before['margin']) * 100


def tone(change):
    return 'blue' if change >= 0 else 'orange'


c1, c2, c3, c4 = st.columns(4)

c1.metric('Sales', f"${now['sales']:,.0f}",
          f"{growth['sales']:+.1%} vs {latest - 1}",
          delta_color=tone(growth['sales']), border=True,
          chart_data=monthly['sales'], chart_type='area')

c2.metric('Profit', f"${now['profit']:,.0f}",
          f"{growth['profit']:+.1%} vs {latest - 1}",
          delta_color=tone(growth['profit']), border=True,
          chart_data=monthly['profit'], chart_type='area')

c3.metric('Profit margin', f"{now['margin']:.1%}",
          f"{margin_change:+.1f} pts vs {latest - 1}",
          delta_color=tone(margin_change), border=True,
          chart_data=monthly['margin'], chart_type='area')

c4.metric('Orders', f"{now['orders']:,}",
          f"{growth['orders']:+.1%} vs {latest - 1}",
          delta_color=tone(growth['orders']), border=True,
          chart_data=monthly['orders'], chart_type='bar')


# Three sideways views
tab_time, tab_where, tab_who = st.tabs(
    ['Over time', 'Where', 'Who']
)


# TAB 1: OVER TIME

with tab_time:

    by_month = (df.assign(month=df['order_date'].dt.month)
                  .groupby(['order_year', 'month'], as_index=False)['sales'].sum())

    by_month['highlight'] = by_month['order_year'].eq(latest).map(
        {True: str(latest), False: 'Earlier years'}
    )

    fig = px.line(
        by_month,
        x='month',
        y='sales',
        color='highlight',
        line_group='order_year',
        color_discrete_map={
            str(latest): '#2E75B6',
            'Earlier years': '#AAAAAA'
        },
        category_orders={
            'highlight': ['Earlier years', str(latest)]
        },
        custom_data=['order_year'],
        title=f"Monthly sales, {df['order_year'].min()}-{latest}",
        template='plotly_white'
    )

    fig.update_traces(line_width=1.5,
                      hovertemplate='%{customdata[0]}, month %{x}: %{y:$,.0f}<extra></extra>')

    fig.update_traces(line_width=3, selector={'name': str(latest)})
    fig.update_layout(showlegend=False)

    fig.update_xaxes(title=None, showgrid=False,
                     tickvals=list(range(1, 13)),
                     ticktext=list(calendar.month_abbr)[1:])

    fig.update_yaxes(title=None, tickformat='$,.0f', rangemode='tozero')

    dec = by_month[by_month['month'] == 12].set_index('order_year')['sales']

    fig.add_annotation(
        x=12, y=dec[latest], text=str(latest),
        showarrow=False, xanchor='left', xshift=8,
        font={'color': '#2E75B6', 'size': 13}
    )

    fig.add_annotation(
        x=12, y=dec.drop(latest).max(),
        text='Earlier years', showarrow=False,
        xanchor='left', xshift=8,
        font={'color': 'slategrey'}
    )

    st.plotly_chart(fig, width='stretch')


# TAB 2: WHERE

with tab_where:

    # Calculate profit margin by state for the latest year
    state_data = (
        this_year.groupby(['state', 'state_code'], as_index=False)
        .agg(sales=('sales', 'sum'), profit=('profit', 'sum'))
    )

    state_data['margin'] = state_data['profit'] / state_data['sales']

    # Calculate profit margin by region
    region_data = (
        this_year.groupby('region', as_index=False)
        .agg(sales=('sales', 'sum'), profit=('profit', 'sum'))
    )

    region_data['margin'] = (
        region_data['profit'] / region_data['sales']
    )

    region_data['result'] = region_data['margin'].apply(
        lambda x: 'Profit' if x >= 0 else 'Loss'
    )

    region_data = region_data.sort_values('margin')

    # Two columns: wider map on the left
    left, right = st.columns([2, 1])

    with left:

        fig = px.choropleth(
            state_data.dropna(subset=['state_code']),
            locations='state_code',
            locationmode='USA-states',
            color='margin',
            hover_name='state',
            hover_data={
                'sales': ':$,.0f',
                'profit': ':$,.0f',
                'margin': ':.1%',
                'state_code': False
            },
            color_continuous_scale=[
                '#E07B39', 'white', '#2E75B6'
            ],
            color_continuous_midpoint=0,
            title=f'Profit margin by state, {latest}',
            labels={'margin': 'Profit margin'},
            scope='usa',
            template='plotly_white'
        )

        fig.update_layout(
            title_x=0,
            height=500,
            coloraxis_colorbar={
                'tickformat': '.0%',
                'title': None
            }
        )

        st.plotly_chart(fig, width='stretch')

    with right:

        fig = px.bar(
            region_data,
            x='margin',
            y='region',
            orientation='h',
            color='result',
            color_discrete_map={
                'Profit': '#2E75B6',
                'Loss': '#E07B39'
            },
            title=f'Profit margin by region, {latest}',
            labels={
                'margin': 'Profit margin',
                'region': ''
            },
            template='plotly_white'
        )

        fig.update_traces(
            marker_line_width=0,
            texttemplate='%{x:.1%}',
            textposition='outside',
            cliponaxis=False
        )

        fig.update_layout(
            title_x=0,
            height=500,
            showlegend=False,
            margin={'l': 10, 'r': 40, 't': 60, 'b': 10}
        )

        fig.update_xaxes(
            tickformat='.0%',
            zeroline=True,
            zerolinecolor='grey'
        )

        fig.update_yaxes(showgrid=False)

        st.plotly_chart(fig, width='stretch')


# TAB 3: WHO

with tab_who:

    seg = (df[df['order_year'] >= latest - 1]
           .groupby(['segment', 'order_year'], as_index=False)[['sales', 'profit']].sum()
           .assign(
               margin=lambda d: d['profit'] / d['sales'],
               year=lambda d: d['order_year'].astype(str)
           ))

    order = (seg[seg['order_year'] == latest]
             .sort_values('sales', ascending=False)['segment'].tolist())

    fig = px.bar(
        seg,
        x='margin',
        y='segment',
        color='year',
        orientation='h',
        barmode='group',
        color_discrete_map={
            str(latest): '#2E75B6',
            str(latest - 1): '#AAAAAA'
        },
        category_orders={
            'segment': order,
            'year': [str(latest), str(latest - 1)]
        },
        hover_data={
            'sales': ':$,.0f',
            'year': True,
            'margin': ':.1%'
        },
        labels={
            'margin': 'Profit margin',
            'segment': '',
            'year': 'Year',
            'sales': 'Sales'
        },
        title=f'Profit margin by customer segment, {latest - 1} and {latest}',
        template='plotly_white'
    )

    fig.update_traces(
        texttemplate='%{x:.1%}',
        textposition='outside',
        cliponaxis=False,
        marker_line_width=0
    )

    fig.update_layout(
        height=500,
        title_x=0,
        bargap=0.35,
        bargroupgap=0.05,
        legend={
            'title': None,
            'orientation': 'h',
            'x': 0,
            'y': 1.1,
            'traceorder': 'reversed'
        }
    )

    fig.update_xaxes(visible=False)
    fig.update_yaxes(showgrid=False)

    st.plotly_chart(fig, width='stretch')
