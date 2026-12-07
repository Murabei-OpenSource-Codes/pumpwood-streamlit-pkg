# pumpwood-streamlit-pkg

Python package to deploy Streamlit dashboards on Pumpwood systems.

<p align="center" width="60%">
  <img src="static_doc/sitelogo-horizontal.png" /> <br>

  <a href="https://en.wikipedia.org/wiki/Cecropia">
    Pumpwood is a native Brazilian tree
  </a> which has a symbiotic relation with ants (Murabei)
</p>

## Objective and motivation

Shared library for Pumpwood Streamlit dashboards: session validation
against the Auth microservice, optional in-app login, shared state helpers,
and a Kong registration script for dashboard routes.

### Why this exists

Dashboard teams need the same auth, error handling, and Pumpwood API
wiring without copying boilerplate into every repository.

### How it is used

Application repos subclass `PumpwoodStreamlitDashboard`, wire
`microservice` and `streamlit_auth`, and call `run()` from `app.py`.
Deploy images may run `PumpwoodStreamlitRegister` once to register the
Kong service and route.

### Scope

Authentication strategies, dashboard base class, and registration live in
this package. Business logic and charts stay in the consuming dashboard app.

## Install

Requires Python 3.6+ and `pumpwood-communication` (see `pyproject`).

From a built wheel or internal index:

```bash
pip install pumpwood-streamlit
```

For local development against this repository:

```bash
pip install -e .
```

## Quick start

`app.py`:

```python
from dashboard import Dashboard

Dashboard().run()
```

`singletons.py` (cookie auth example — see **Authentication** for login
page mode):

```python
import os
from pumpwood_communication.microservices import PumpWoodMicroService
from pumpwood_streamlit.authentication import StreamlitPumpwoodAuthentication

microservice = PumpWoodMicroService(
    name="my-dashboard-ms",
    server_url=os.environ["MICROSERVICE_URL"],
)
streamlit_auth = StreamlitPumpwoodAuthentication(microservice=microservice)
```

`dashboard.py`:

```python
from pumpwood_streamlit.dashboard import PumpwoodStreamlitDashboard
from singletons import microservice, streamlit_auth


class Dashboard(PumpwoodStreamlitDashboard):
    microservice = microservice
    streamlit_auth = streamlit_auth

    def set_page_config(self):
        ...

    def main_view(self):
        ...
```

## Authentication

Pumpwood Streamlit dashboards always validate the session against the
Pumpwood Auth microservice before rendering `main_view()`. The package
ships two concrete strategies. Pick **one** per application.

| Strategy | Class | Where the token lives | Typical deployment |
|----------|-------|----------------------|-------------------|
| Shared Pumpwood login (cookie) | `StreamlitPumpwoodAuthentication` | Browser cookie `PumpwoodAuthorization` | User already logged into Pumpwood; Kong or the portal sets the cookie |
| Dashboard login page | `StreamlitUserAuthentication` + `StreamlitUserAuthenticationLoginView` | Streamlit session state (`PumpwoodAuthorizationToken`) | Stand-alone Streamlit URL without portal cookies |

Both strategies implement `StreamlitAuthenticationABC`:

- `get_auth_header()` — builds the `Authorization` header sent to the API.
- `check_if_logged(raise_error=True)` — asks `microservice.check_if_logged()`
  whether the header is still valid.

`PumpwoodStreamlitDashboard.run()` calls
`self.streamlit_auth.check_if_logged()` with the default
`raise_error=True`. If validation fails, it catches
`PumpwoodStreamlitUnauthorizedException` and renders
`authentication_error_page()` (override that method for a custom message).

## Shared wiring (both strategies)

Every dashboard app needs the same skeleton:

1. **`PumpWoodMicroService`** — configured for your environment (base URL,
   service user for registration scripts, etc.) via `pumpwood-communication`.
2. **`streamlit_auth`** — instance of either
   `StreamlitPumpwoodAuthentication` or `StreamlitUserAuthentication`,
   constructed with that microservice.
3. **Dashboard class** — subclass of `PumpwoodStreamlitDashboard` exposing
   both as properties (often via a small `singletons.py` module).
4. **`app.py`** — creates the dashboard and calls `dash_obj.run()`.

Example `singletons.py` (adjust env vars and service name to your project):

```python
import os
from pumpwood_communication.microservices import PumpWoodMicroService
from pumpwood_streamlit.authentication import (
    StreamlitPumpwoodAuthentication,
    StreamlitUserAuthentication,
)

MICROSERVICE_URL = os.environ["MICROSERVICE_URL"]

microservice = PumpWoodMicroService(
    name="my-dashboard-ms",
    server_url=MICROSERVICE_URL,
)

# Use ONE of the following lines (not both):

streamlit_auth = StreamlitPumpwoodAuthentication(microservice=microservice)
# streamlit_auth = StreamlitUserAuthentication(microservice=microservice)
```

Example minimal dashboard class:

```python
from pumpwood_streamlit.dashboard import PumpwoodStreamlitDashboard
from singletons import microservice, streamlit_auth


class Dashboard(PumpwoodStreamlitDashboard):
    microservice = microservice
    streamlit_auth = streamlit_auth

    def set_page_config(self):
        ...

    def main_view(self):
        ...
```

When you call backend endpoints from `main_view()`, pass the same header
your auth object would produce, for example
`auth_header=self.streamlit_auth.get_auth_header()`.

## Option 1 — Token only (Pumpwood cookie)

Use this when users reach the dashboard **after** authenticating in the
Pumpwood ecosystem. The browser (or reverse proxy) already holds a session
token in the **`PumpwoodAuthorization`** cookie.

### How it works

1. `StreamlitPumpwoodAuthentication.get_auth_header()` reads
   `st.context.cookies["PumpwoodAuthorization"]`.
2. If the cookie exists, the header becomes
   `{"Authorization": "Token <cookie-value>"}` (the package adds the
   `Token ` prefix).
3. `check_if_logged()` forwards that header to the Auth microservice. If the
   token is missing, expired, or revoked, validation fails.

### What you implement

- Set `streamlit_auth = StreamlitPumpwoodAuthentication(microservice=...)`.
- Use the default `PumpwoodStreamlitDashboard.run()` — no login UI in the
  dashboard.
- Ensure Kong / the portal / your IdP flow sets `PumpwoodAuthorization` on
  requests to the Streamlit app host (same-site or configured cookie domain).

### When validation fails

The default path shows `authentication_error_page()` (a short “log in again”
title). Users must re-authenticate in the **portal**, not inside Streamlit,
because this mode does not collect username and password.

### Local development without cookies

For local runs only, you may set:

- `DEBUG_AUTHORIZATION_TOKEN` — full header value, e.g.
  `Token your-dev-token-here` (passed through as `Authorization` unchanged).
- Do **not** set this when `DEPLOY=TRUE` (production guard raises
  `PumpwoodStreamlitConfigException`).

## Option 2 — Login page (username and password)

Use this when the Streamlit app is opened **directly** (no Pumpwood cookie).
Users sign in on a form inside the app; the token is stored in Streamlit
session state for later reruns.

### How it works

1. `StreamlitUserAuthentication` stores the logged-in header in state key
   `PumpwoodAuthorizationToken` via `StateManager`.
2. `StreamlitUserAuthenticationLoginView.render()` draws the login form
   (logo, username, password, **Entrar** button).
3. On **Entrar**, `login_on_click()` builds a temporary
   `PumpWoodMicroService` with the typed credentials, calls `login()`, reads
   `get_auth_header()["auth_header"]`, and persists it with
   `streamlit_auth.set_auth_header(...)`.
4. On the next run, `get_auth_header()` returns that dict and
   `check_if_logged()` validates it like the cookie mode.

Pass the dashboard’s `streamlit_auth` instance into
`StreamlitUserAuthenticationLoginView.render(streamlit_auth=...)` and
sidebar logout callbacks (`logout_on_click` with the same instance via
`kwargs`).

### Required environment variables (login view)

| Variable | Purpose |
|----------|---------|
| `MICROSERVICE_URL` | Base URL used by the login microservice client |
| `LOGO_URL` | Image URL rendered above the form (optional branding) |

### What you implement

1. `streamlit_auth = StreamlitUserAuthentication(microservice=...)`.
2. **Override `run()`** so unauthenticated users see the login page instead
   of the generic error page. The default `run()` always raises on failed
   login and then shows `authentication_error_page()`.

Recommended pattern:

```python
import streamlit as st
from pumpwood_communication.exceptions import PumpWoodException
from pumpwood_streamlit.dashboard import PumpwoodStreamlitDashboard
from pumpwood_streamlit.authentication import (
    StreamlitUserAuthenticationLoginView,
)
from pumpwood_streamlit.exceptions import PumpwoodStreamlitUnauthorizedException
from singletons import microservice, streamlit_auth


class Dashboard(PumpwoodStreamlitDashboard):
    microservice = microservice
    streamlit_auth = streamlit_auth

    def set_page_config(self):
        st.set_page_config(page_title="My dashboard", layout="wide")

    def run(self):
        self.set_page_config()
        self.set_style()
        try:
            if not self.streamlit_auth.check_if_logged(raise_error=False):
                StreamlitUserAuthenticationLoginView.render(
                    streamlit_auth=self.streamlit_auth)
                return
            self.main_view()
        except PumpwoodStreamlitUnauthorizedException:
            self.authentication_error_page()
        except PumpWoodException as exc:
            self.error_handler(exception=exc)

    def main_view(self):
        ...
```

After a successful login, Streamlit reruns; `check_if_logged()` should pass
and `main_view()` runs. Wrong credentials set a Portuguese error message on
the form (“Erro ao executar o login”).

### Logout

Call `streamlit_auth.logout()` to clear session state, or wire
`StreamlitUserAuthenticationLoginView.logout_on_click` to a sidebar button
with `kwargs={"streamlit_auth": self.streamlit_auth}` (if you expose logout
in the UI).

### Local development

The same `DEBUG_AUTHORIZATION_TOKEN` / `DEPLOY` rules apply as in cookie
mode, bypassing the login form when the variable is set locally.

## Choosing a strategy

```text
User arrives with PumpwoodAuthorization cookie?
  yes → StreamlitPumpwoodAuthentication + default run()
  no  → StreamlitUserAuthentication + LoginView + custom run()
```

You can customize `authentication_error_page()` in either mode—for example
to link back to the corporate portal in cookie mode, or to explain session
expiry in login-page mode.

## Authentication-related environment variables

| Variable | Applies to | Description |
|----------|------------|-------------|
| `MICROSERVICE_URL` | Login view, microservice client | Backend base URL |
| `LOGO_URL` | Login view | Logo on the login screen |
| `DEBUG_AUTHORIZATION_TOKEN` | Both (dev only) | Fixed `Authorization` header for local testing |
| `DEPLOY` | Both | When `TRUE`, forbids `DEBUG_AUTHORIZATION_TOKEN` in production |

See also `DEBUG_FILES_PATH` in the package docstring for state debugging.

## Kong registration

`PumpwoodStreamlitRegister.run()` registers the Streamlit service and Kong
route using a service-user login. Typical use: init container or one-shot
job in deploy.

| Variable | Purpose |
|----------|---------|
| `MICROSERVICE_NAME` | Auth microservice client name |
| `MICROSERVICE_URL` | Auth microservice base URL |
| `MICROSERVICE_USERNAME` | Service user for registration |
| `MICROSERVICE_PASSWORD` | Service user password |
| `DASHBOARD_NAME` | Short name used in route and Kong metadata |
| `SERVICE_URL` | Upstream URL Kong proxies to (Streamlit service) |

Route path defaults to `/streamlit/{DASHBOARD_NAME}` (see
`pumpwood_streamlit.register`).

## Documentation

Generated API reference:
[murabei-opensource-codes.github.io/.../pumpwood_streamlit.html](https://murabei-opensource-codes.github.io/pumpwood-streamlit-pkg/pumpwood_streamlit.html)

## Example

US Population dashboard sample (from Streamlit’s public demo). The subclass
must still expose `microservice` and `streamlit_auth` like **Quick start**.

```python
import os
import streamlit as st
import pandas as pd
import altair as alt
import plotly.express as px
from pumpwood_streamlit.dashboard import PumpwoodStreamlitDashboard
from singletons import microservice, streamlit_auth


class Dashboard(PumpwoodStreamlitDashboard):
    microservice = microservice
    streamlit_auth = streamlit_auth

    def set_page_config(self):
        #######################
        # Page configuration
        st.set_page_config(
            page_title="US Population Dashboard",
            page_icon="🏂",
            layout="wide",
            initial_sidebar_state="expanded")

    def main_view(self):
        alt.themes.enable("dark")

        #######################
        # Load data
        file_path = os.path.join(
            os.path.dirname(__file__),
            'data/us-population-2010-2019-reshaped.csv')
        df_reshaped = pd.read_csv(file_path)


        #######################
        # Sidebar
        with st.sidebar:
            st.title('🏂 US Population Dashboard')

            year_list = list(df_reshaped.year.unique())[::-1]

            selected_year = st.selectbox('Select a year', year_list)
            df_selected_year = df_reshaped[df_reshaped.year == selected_year]
            df_selected_year_sorted = df_selected_year.sort_values(by="population", ascending=False)

            color_theme_list = ['blues', 'cividis', 'greens', 'inferno', 'magma', 'plasma', 'reds', 'rainbow', 'turbo', 'viridis']
            selected_color_theme = st.selectbox('Select a color theme', color_theme_list)


        #######################
        # Plots

        # Heatmap
        def make_heatmap(input_df, input_y, input_x, input_color, input_color_theme):
            heatmap = alt.Chart(input_df).mark_rect().encode(
                    y=alt.Y(f'{input_y}:O', axis=alt.Axis(title="Year", titleFontSize=18, titlePadding=15, titleFontWeight=900, labelAngle=0)),
                    x=alt.X(f'{input_x}:O', axis=alt.Axis(title="", titleFontSize=18, titlePadding=15, titleFontWeight=900)),
                    color=alt.Color(f'max({input_color}):Q',
                                     legend=None,
                                     scale=alt.Scale(scheme=input_color_theme)),
                    stroke=alt.value('black'),
                    strokeWidth=alt.value(0.25),
                ).properties(width=900
                ).configure_axis(
                labelFontSize=12,
                titleFontSize=12
                )
            # height=300
            return heatmap

        # Choropleth map
        def make_choropleth(input_df, input_id, input_column, input_color_theme):
            choropleth = px.choropleth(input_df, locations=input_id, color=input_column, locationmode="USA-states",
                                       color_continuous_scale=input_color_theme,
                                       range_color=(0, max(df_selected_year.population)),
                                       scope="usa",
                                       labels={'population':'Population'}
                                      )
            choropleth.update_layout(
                template='plotly_dark',
                plot_bgcolor='rgba(0, 0, 0, 0)',
                paper_bgcolor='rgba(0, 0, 0, 0)',
                margin=dict(l=0, r=0, t=0, b=0),
                height=350
            )
            return choropleth


        # Donut chart
        def make_donut(input_response, input_text, input_color):
          if input_color == 'blue':
              chart_color = ['#29b5e8', '#155F7A']
          if input_color == 'green':
              chart_color = ['#27AE60', '#12783D']
          if input_color == 'orange':
              chart_color = ['#F39C12', '#875A12']
          if input_color == 'red':
              chart_color = ['#E74C3C', '#781F16']

          source = pd.DataFrame({
              "Topic": ['', input_text],
              "% value": [100-input_response, input_response]
          })
          source_bg = pd.DataFrame({
              "Topic": ['', input_text],
              "% value": [100, 0]
          })

          plot = alt.Chart(source).mark_arc(innerRadius=45, cornerRadius=25).encode(
              theta="% value",
              color= alt.Color("Topic:N",
                              scale=alt.Scale(
                                  #domain=['A', 'B'],
                                  domain=[input_text, ''],
                                  # range=['#29b5e8', '#155F7A']),  # 31333F
                                  range=chart_color),
                              legend=None),
          ).properties(width=130, height=130)

          text = plot.mark_text(align='center', color="#29b5e8", font="Lato", fontSize=32, fontWeight=700, fontStyle="italic").encode(text=alt.value(f'{input_response} %'))
          plot_bg = alt.Chart(source_bg).mark_arc(innerRadius=45, cornerRadius=20).encode(
              theta="% value",
              color= alt.Color("Topic:N",
                              scale=alt.Scale(
                                  # domain=['A', 'B'],
                                  domain=[input_text, ''],
                                  range=chart_color),  # 31333F
                              legend=None),
          ).properties(width=130, height=130)
          return plot_bg + plot + text

        # Convert population to text
        def format_number(num):
            if num > 1000000:
                if not num % 1000000:
                    return f'{num // 1000000} M'
                return f'{round(num / 1000000, 1)} M'
            return f'{num // 1000} K'

        # Calculation year-over-year population migrations
        def calculate_population_difference(input_df, input_year):
          selected_year_data = input_df[input_df['year'] == input_year].reset_index()
          previous_year_data = input_df[input_df['year'] == input_year - 1].reset_index()
          selected_year_data['population_difference'] = selected_year_data.population.sub(previous_year_data.population, fill_value=0)
          return pd.concat([selected_year_data.states, selected_year_data.id, selected_year_data.population, selected_year_data.population_difference], axis=1).sort_values(by="population_difference", ascending=False)


        #######################
        # Dashboard Main Panel
        col = st.columns((1.5, 4.5, 2), gap='medium')

        with col[0]:
            st.markdown('#### Gains/Losses')

            df_population_difference_sorted = calculate_population_difference(df_reshaped, selected_year)

            if selected_year > 2010:
                first_state_name = df_population_difference_sorted.states.iloc[0]
                first_state_population = format_number(df_population_difference_sorted.population.iloc[0])
                first_state_delta = format_number(df_population_difference_sorted.population_difference.iloc[0])
            else:
                first_state_name = '-'
                first_state_population = '-'
                first_state_delta = ''
            st.metric(label=first_state_name, value=first_state_population, delta=first_state_delta)

            if selected_year > 2010:
                last_state_name = df_population_difference_sorted.states.iloc[-1]
                last_state_population = format_number(df_population_difference_sorted.population.iloc[-1])
                last_state_delta = format_number(df_population_difference_sorted.population_difference.iloc[-1])
            else:
                last_state_name = '-'
                last_state_population = '-'
                last_state_delta = ''
            st.metric(label=last_state_name, value=last_state_population, delta=last_state_delta)


            st.markdown('#### States Migration')

            if selected_year > 2010:
                # Filter states with population difference > 50000
                # df_greater_50000 = df_population_difference_sorted[df_population_difference_sorted.population_difference_absolute > 50000]
                df_greater_50000 = df_population_difference_sorted[df_population_difference_sorted.population_difference > 50000]
                df_less_50000 = df_population_difference_sorted[df_population_difference_sorted.population_difference < -50000]

                # % of States with population difference > 50000
                states_migration_greater = round((len(df_greater_50000)/df_population_difference_sorted.states.nunique())*100)
                states_migration_less = round((len(df_less_50000)/df_population_difference_sorted.states.nunique())*100)
                donut_chart_greater = make_donut(states_migration_greater, 'Inbound Migration', 'green')
                donut_chart_less = make_donut(states_migration_less, 'Outbound Migration', 'red')
            else:
                states_migration_greater = 0
                states_migration_less = 0
                donut_chart_greater = make_donut(states_migration_greater, 'Inbound Migration', 'green')
                donut_chart_less = make_donut(states_migration_less, 'Outbound Migration', 'red')

            migrations_col = st.columns((0.2, 1, 0.2))
            with migrations_col[1]:
                st.write('Inbound')
                st.altair_chart(donut_chart_greater)
                st.write('Outbound')
                st.altair_chart(donut_chart_less)

        with col[1]:
            st.markdown('#### Total Population')

            choropleth = make_choropleth(df_selected_year, 'states_code', 'population', selected_color_theme)
            st.plotly_chart(choropleth, use_container_width=True)

            heatmap = make_heatmap(df_reshaped, 'year', 'states', 'population', selected_color_theme)
            st.altair_chart(heatmap, use_container_width=True)

        with col[2]:
            st.markdown('#### Top States')

            st.dataframe(df_selected_year_sorted,
                         column_order=("states", "population"),
                         hide_index=True,
                         width=None,
                         column_config={
                            "states": st.column_config.TextColumn(
                                "States",
                            ),
                            "population": st.column_config.ProgressColumn(
                                "Population",
                                format="%f",
                                min_value=0,
                                max_value=max(df_selected_year_sorted.population),
                             )}
                         )

            with st.expander('About', expanded=True):
                st.write('''
                    - Data: [U.S. Census Bureau](https://www.census.gov/data/datasets/time-series/demo/popest/2010s-state-total.html).
                    - :orange[**Gains/Losses**]: states with high inbound/ outbound migration for selected year
                    - :orange[**States Migration**]: percentage of states with annual inbound/ outbound migration > 50,000
                    ''')
```
