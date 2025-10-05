# Coding Best Practices

This document outlines the coding standards and best practices employed in this project. While examples are provided in Python/Flask context, the principles are technology-agnostic and apply to software development broadly.

---

## Table of Contents
1. [Architectural & Design Patterns](#architectural--design-patterns)
2. [Code Organization](#code-organization)
3. [Type Safety & Documentation](#type-safety--documentation)
4. [Data Management](#data-management)
5. [Security Best Practices](#security-best-practices)
6. [Testing Practices](#testing-practices)
7. [Code Quality](#code-quality)
8. [Development Workflow](#development-workflow)
9. [Language-Specific Practices](#language-specific-practices)
10. [API Design](#api-design)
11. [Preferred Libraries & Technologies](#preferred-libraries--technologies)

---

## Architectural & Design Patterns

### Domain-Driven Design (DDD)

**Principle**: Organize code around business domains rather than technical layers.

**Implementation**:
- **Domain Layer** ([core/](core/)) - Contains pure business logic, domain models, and business rules
  - Entities represent business concepts (e.g., `CountryRatingModel`, `IndicatorModel`)
  - Value objects are immutable data structures
  - Domain services orchestrate complex business operations
  - No dependencies on infrastructure or presentation layers

- **Presentation Layer** ([web/](web/)) - Handles user interface and HTTP concerns
  - Views handle request/response cycles
  - Forms manage input validation
  - Templates render UI
  - No business logic - delegates to domain layer

- **Infrastructure Layer** ([core/infrastructure/](core/infrastructure/)) - Technical capabilities
  - Database models and ORM mappings
  - External service integrations
  - Cross-cutting concerns (audit, logging)

**Benefits**:
- Business logic isolated and testable
- Changes to UI don't affect business rules
- Domain experts can understand core/ directory
- Easier to port to different frameworks

**Example Structure**:
```
core/crm/                    # Domain: Customer Risk Management
  ├── entities.py            # Business objects (CountryRatingModel)
  ├── services.py            # Business operations (RiskListService)
  └── repositories.py        # Data access abstraction

web/crm/                     # Presentation: CRM UI
  ├── views.py               # HTTP request handlers
  ├── forms.py               # Input validation
  └── templates/             # HTML rendering

core/infrastructure/         # Infrastructure
  ├── risk_list_models.py    # ORM mappings
  ├── mixins/audit_mixin.py  # Cross-cutting concerns
  └── database.py            # DB connection
```

---

### Service Layer Pattern

**Principle**: Encapsulate business logic in dedicated service classes that coordinate between entities and data access.

**Implementation**:
- Each service class focuses on one domain area (Single Responsibility)
- Services coordinate multiple entities and repositories
- Services contain no infrastructure knowledge (no SQL, no HTTP)
- Services define transaction boundaries

**Service Responsibilities**:
1. **Orchestration** - Coordinate multiple entities and repositories
2. **Business Rules** - Enforce constraints and validation
3. **Transaction Management** - Define atomicity boundaries
4. **Domain Event Handling** - Publish events for side effects

**Anti-patterns to Avoid**:
- ❌ Services calling other services excessively (tight coupling)
- ❌ Services with no business logic (just pass-through to repository)
- ❌ Fat services doing everything (violates SRP)
- ❌ Services containing SQL or HTTP logic

**Example**:
```python
class RiskListService:
    """
    Coordinates country risk rating operations.

    Responsibilities:
    - Retrieve ratings with business filtering
    - Apply rating changes with validation
    - Coordinate between ratings, categories, and audit logs
    """

    @staticmethod
    def get_active_country_rating(
        session,
        group: Group,
        country: Country
    ) -> CountryRatingModel | None:
        """
        Get the currently active rating for a country.

        Business rule: ADOPTED ratings take precedence over PROPOSED.
        """
        # 1. Try to get ADOPTED rating
        ratings = RiskListService.get_country_ratings(
            session=session,
            group=group,
            country=country,
            status_filter=[CountryRatingStatus.ADOPTED]
        )
        if ratings:
            return ratings[0]  # Highest priority

        # 2. Fall back to PROPOSED if no ADOPTED rating
        ratings = RiskListService.get_country_ratings(
            session=session,
            group=group,
            country=country,
            status_filter=[CountryRatingStatus.PROPOSED]
        )
        return ratings[0] if ratings else None
```

---

### Strategy Pattern

**Principle**: Define a family of algorithms, encapsulate each one, and make them interchangeable.

**When to Use**:
- Multiple ways to perform the same operation
- Algorithm varies based on runtime conditions
- Want to avoid complex conditional logic

**Implementation in This Project**:
- Rating changes use different strategies based on change type
- Abstract base class defines contract: [core/rating_change/strategies/abstract.py](core/rating_change/strategies/abstract.py)
- Concrete strategies implement specific workflows:
  - `calc_only` - Pure calculation, no manual overrides
  - `calc_with_override` - Calculation with manual adjustment
  - `proxy_group_override` - Apply one group's ratings to another

**Benefits**:
- Easy to add new change types without modifying existing code (Open/Closed Principle)
- Each strategy is isolated and testable
- Business logic is explicit, not hidden in conditionals

**Example**:
```python
# Abstract strategy interface
class ChangeStrategyAbstract(abc.ABC):
    @abc.abstractmethod
    def process(
        self,
        db_session,
        country_alpha2: str,
        group_id: int,
        effective_date: dt.date,
        change_detail: dict,
        new_ratings: list[dict],
        author: User,
    ):
        """Process a rating change according to this strategy."""
        ...

# Concrete strategy
class CalcOnlyStrategy(ChangeStrategyAbstract):
    """Pure calculation strategy - no manual overrides."""

    def process(self, ...):
        # Specific implementation for calculation-only changes
        ...

# Strategy selection
def get_strategy(change_type: str) -> ChangeStrategyAbstract:
    strategies = {
        'calc_only': CalcOnlyStrategy(),
        'calc_with_override': CalcWithOverrideStrategy(),
        'proxy_group_override': ProxyGroupOverrideStrategy(),
    }
    return strategies.get(change_type)
```

---

### Repository Pattern

**Principle**: Separate data access logic from business logic by introducing an abstraction layer.

**Implementation**:
- Service layer depends on repository interface, not concrete database
- Repositories handle all database queries
- Domain layer never imports ORM models directly

**Benefits**:
- Business logic doesn't know about database structure
- Can swap database implementations (SQL → NoSQL)
- Easier to test (mock repositories)
- Optimizations contained in one place

**Example**:
```python
# Service layer (domain)
class RiskListService:
    @staticmethod
    def get_active_risk_list(session, group: Group) -> list[CountryRatingModel]:
        """Get all active ratings for a group."""
        # Service delegates to repository
        ratings = RatingRepository.find_active_by_group(session, group)
        # Service applies business logic
        return filter_by_highest_priority(ratings, index_value='country')

# Repository layer (infrastructure)
class RatingRepository:
    @staticmethod
    def find_active_by_group(session, group: Group) -> list[CountryRating]:
        """Repository handles database query."""
        return (
            session.query(CountryRating)
            .filter(
                CountryRating.group_id == group.id,
                CountryRating.status == CountryRatingStatus.ADOPTED,
            )
            .order_by(CountryRating.country_id)
            .all()
        )
```

---

### Factory Pattern

**Principle**: Create objects through a factory function/method rather than direct instantiation.

**When to Use**:
- Object creation is complex or configuration-dependent
- Need multiple instances with different configurations
- Want to abstract creation logic

**Implementation**:
- Application factory: `create_app()` in [web/application.py](web/application.py)
- Supports configuration overrides for testing
- Enables multiple application instances (multi-tenancy)

**Benefits**:
- Testing: inject test configuration easily
- Flexibility: change creation logic without affecting consumers
- Separation: creation logic separate from usage

**Example**:
```python
def create_app(config_class=DefaultConfig, config_overrides: dict | None = None):
    """
    Application factory creates configured Flask app.

    Args:
        config_class: Base configuration class
        config_overrides: Dict of config values to override (for testing)

    Returns:
        Configured Flask application instance
    """
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Testing override
    if config_overrides:
        app.config.update(config_overrides)

    # Initialize extensions
    db.init_app(app)
    security.init_app(app, user_datastore)

    # Register blueprints
    app.register_blueprint(riskmodel_app)

    return app

# Production usage
app = create_app(ProductionConfig)

# Test usage
test_app = create_app(TestConfig, {'TESTING': True, 'DATABASE_URI': 'sqlite:///:memory:'})
```

---

## Code Organization

### Modular Configuration

**Principle**: Break configuration into composable modules rather than monolithic config files.

**Implementation**:
- **Base Classes**: Define common configuration in [config/mixins/](config/mixins/)
  - `DatabaseBaseConfig` - Database connection settings
  - `SecurityBaseConfig` - Authentication and authorization
  - `MailConfig` - Email service configuration

- **Environment Classes**: Compose mixins for each environment
  ```python
  class DevelopmentConfig(DatabaseDevConfig, SecurityDevConfig, FlaskDevConfig):
      DEBUG = True

  class ProductionConfig(DatabaseProdConfig, SecurityProdConfig, FlaskProdConfig):
      DEBUG = False
  ```

**Benefits**:
- Reuse common configuration across environments
- Override only what changes per environment
- Clear separation of concerns (DB config ≠ security config)
- Easy to add new configuration aspects

**Directory Structure**:
```
config/
  ├── mixins/
  │   ├── database.py      # DatabaseDevConfig, DatabaseProdConfig
  │   ├── security.py      # SecurityDevConfig, SecurityProdConfig
  │   ├── mail.py          # MailConfig
  │   └── flask.py         # FlaskDevConfig, FlaskProdConfig
  ├── dev.py               # DevelopmentConfig (composes mixins)
  ├── test.py              # TestConfig
  ├── stg.py               # StagingConfig
  └── pro.py               # ProductionConfig
```

---

### Clear Module Structure

**Principle**: Organize code by business domain, not technical function.

**Wrong (Technical Organization)**:
```
src/
  ├── models/           # All models together
  ├── services/         # All services together
  ├── controllers/      # All controllers together
  └── utils/            # Misc utilities
```

**Right (Domain Organization)**:
```
core/
  ├── crm/                      # Customer Risk Management domain
  │   ├── risk_list/
  │   │   ├── entities.py       # Domain models
  │   │   └── services.py       # Business logic
  │   ├── risk_data/
  │   │   ├── entities.py
  │   │   └── services.py
  │   └── risk_profile/
  │       ├── entities.py
  │       └── services.py
  ├── rating_change/            # Rating Change domain
  │   ├── entities.py
  │   ├── services.py
  │   └── strategies/           # Strategy pattern implementations
  ├── news_feed/                # News Feed domain
  ├── user_registration/        # User Registration domain
  └── infrastructure/           # Shared technical concerns
```

**Benefits**:
- Related code is physically close
- Easy to find code for a feature
- Can extract a domain to microservice later
- Minimal cross-domain dependencies

---

### Separation of Concerns

**Principle**: Each layer/component has one responsibility.

**Layer Definitions**:

1. **Entities** (`entities.py`)
   - Domain models and business rules
   - Pure Python objects (no framework dependencies)
   - Immutable where possible (dataclasses)
   - Self-validating (enforce invariants)

2. **Services** (`services.py`)
   - Business logic orchestration
   - Coordinate entities and repositories
   - Define transaction boundaries
   - No infrastructure knowledge

3. **Presenters** (`presenters/`)
   - Format data for specific views
   - Transform domain models → DTOs
   - UI-specific calculations (totals, formatting)
   - No business logic

4. **Repositories** (`repo.py` or in infrastructure/)
   - Data access abstraction
   - Translate between domain models and database models
   - Query optimization
   - No business logic

5. **Views** (`views.py`)
   - HTTP request/response handling
   - Route definitions
   - Authentication/authorization checks
   - Delegates to services for business logic

6. **Forms** (`forms.py`)
   - Input validation
   - Type coercion
   - Field-level validation rules
   - No business logic (business validation in services)

**Example of Separation**:
```python
# entities.py - Business rules
@dataclass
class CountryRatingModel:
    status: CountryRatingStatus

    def adopt(self, effective_date: dt.date) -> None:
        """Business rule: can only adopt NEW or PROPOSED ratings."""
        if self.status not in [CountryRatingStatus.NEW, CountryRatingStatus.PROPOSED]:
            raise CountryRatingException(f'Cannot adopt {self.status} rating')
        self.status = CountryRatingStatus.ADOPTED
        self.effective_from = effective_date

# services.py - Orchestration
class RiskListService:
    @staticmethod
    def adopt_rating(session, rating: CountryRatingModel) -> None:
        """Orchestrate rating adoption."""
        effective_date = dt.datetime.utcnow().date()

        # Use entity business rule
        rating.adopt(effective_date=effective_date)

        # Persist change
        RiskListService.update_rating_status(session, rating)

# views.py - HTTP handling
@riskmodel_app.route('/ratings/<int:rating_id>/adopt', methods=['POST'])
@login_required
def adopt_rating_view(rating_id):
    """HTTP endpoint for rating adoption."""
    # 1. Load data
    rating = RiskListService.get_rating_by_id(db.session, rating_id)

    # 2. Delegate to service
    try:
        RiskListService.adopt_rating(db.session, rating)
        flash('Rating adopted successfully')
    except CountryRatingException as e:
        flash(f'Error: {e}', 'error')

    # 3. Return response
    return redirect(url_for('riskmodel_app.ratings_list'))
```

---

## Type Safety & Documentation

### Type Hints

**Principle**: Annotate all function signatures with types to catch errors early and improve IDE support.

**Guidelines**:
- **All public functions** must have type hints
- **Return types** are mandatory
- **Complex types** use proper annotations (`list[Model]`, `dict[str, int]`)
- **Optional values** explicitly marked (`| None` or `Optional[T]`)

**Import Convention**:
```python
import typing as t  # Consistent alias across codebase
```

**Type Annotation Levels**:

1. **Basic Types**:
   ```python
   def calculate_score(value: int, weight: float) -> float:
       return value * weight
   ```

2. **Collections**:
   ```python
   # Modern syntax (Python 3.9+)
   def get_ratings(country: Country) -> list[CountryRatingModel]:
       ...

   # Generic collections
   def group_by_category(ratings: list[Rating]) -> dict[int, list[Rating]]:
       ...
   ```

3. **Optional Values**:
   ```python
   # Modern union syntax (Python 3.10+)
   def find_user(email: str) -> User | None:
       ...

   # Legacy syntax
   def find_user(email: str) -> t.Optional[User]:
       ...
   ```

4. **Union Types**:
   ```python
   def process_id(id: int | str) -> str:
       return str(id)
   ```

5. **Complex Types**:
   ```python
   from collections.abc import Callable

   def apply_transform(
       items: list[Item],
       transform: Callable[[Item], str]
   ) -> list[str]:
       return [transform(item) for item in items]
   ```

**Benefits**:
- Catch type errors before runtime (with mypy)
- Better IDE autocomplete and refactoring
- Self-documenting code
- Easier onboarding for new developers

---

### Protocol Classes

**Principle**: Define interfaces using Protocol classes for structural typing (duck typing with type safety).

**When to Use**:
- Define what an object must do, not what it must be
- Avoid tight coupling to concrete classes
- Enable dependency inversion

**Implementation**:
```python
import typing as t

class Country(t.Protocol):
    """
    Protocol defining the interface for country objects.

    Any object with these attributes can be used where Country is expected,
    without inheritance.
    """
    alpha2: str
    name: str
    alpha3: str
    region: str
    subregion: str
    get_name: t.Callable

class User(t.Protocol):
    """Protocol for user objects."""
    id: int
    email: str
    userstamp: str

# Service depends on protocol, not concrete class
def create_rating(
    country: Country,  # Any object matching protocol
    created_by: User,  # Works with ORM User, test doubles, etc.
) -> CountryRatingModel:
    return CountryRatingModel(
        country=country,
        created_by=created_by,
        ...
    )
```

**Benefits**:
- Domain layer doesn't depend on ORM models
- Easy to create test doubles
- Supports gradual typing
- More flexible than inheritance

---

### Dataclasses

**Principle**: Use dataclasses for value objects and domain models to reduce boilerplate.

**When to Use**:
- Domain models (entities, value objects)
- DTOs (Data Transfer Objects)
- Configuration objects
- Any class that's primarily data

**Features Used**:
```python
from dataclasses import dataclass, field
import typing as t
import datetime as dt

@dataclass
class CountryRatingModel:
    """
    Domain model for country risk ratings.

    Immutable by design (frozen=True prevents changes after creation).
    """
    # Required fields (no default)
    country: Country
    category: int
    source: CountryRatingSource
    status: CountryRatingStatus
    effective_from: dt.date | None

    # Optional fields with defaults
    effective_to: t.Optional[dt.date] = None
    baseline_category: t.Optional[int] = None
    rationale: t.Optional[str] = None
    group: t.Optional[Group] = None

    # Fields with complex defaults (use field())
    created_on: dt.datetime = field(default_factory=lambda: dt.datetime.now(dt.timezone.utc))
    created_by: t.Optional[User] = None
    modified_on: t.Optional[dt.datetime] = None
    modified_by: t.Optional[User] = None
    id: t.Optional[int] = None

    # Computed properties
    @property
    def priority(self) -> int:
        """Rating priority based on source (lower value = higher priority)."""
        return self.source.value

    @property
    def is_active(self) -> bool:
        """Whether this rating is currently active."""
        return self.status == CountryRatingStatus.ADOPTED

    # Business logic methods
    def adopt(self, effective_date: dt.date) -> None:
        """
        Adopt this rating, making it active.

        Raises:
            CountryRatingException: If rating cannot be adopted
        """
        if self.status not in [CountryRatingStatus.NEW, CountryRatingStatus.PROPOSED]:
            raise CountryRatingException(
                f'Status is {self.status}: cannot update to ADOPTED'
            )
        self.status = CountryRatingStatus.ADOPTED
        self.effective_from = effective_date
```

**Benefits**:
- Auto-generates `__init__`, `__repr__`, `__eq__`
- Type hints are enforced
- Less boilerplate than manual classes
- Immutability option (`frozen=True`)

---

### Enums

**Principle**: Use enums for all constants and state values to prevent magic strings/numbers.

**When to Use**:
- Status values (NEW, APPROVED, REJECTED)
- Types/categories (MANUAL, CALCULATED)
- Configuration options
- Any fixed set of values

**Implementation**:
```python
from enum import Enum, auto

class CountryRatingStatus(Enum):
    """
    Lifecycle states for country ratings.

    State transitions:
    - NEW → PROPOSED (submit for review)
    - PROPOSED → ADOPTED (approve)
    - PROPOSED → REJECTED (reject)
    - ADOPTED → REVOKED (remove)
    """
    NEW = auto()       # Just created
    PROPOSED = auto()  # Awaiting approval
    ADOPTED = auto()   # Active/approved
    REJECTED = auto()  # Rejected during review
    REVOKED = auto()   # Previously adopted, now removed

class CountryRatingSource(Enum):
    """
    Source of rating with priority value.

    Lower numeric value = higher priority.
    Manual overrides take precedence over calculations.
    """
    GROUP_MANUAL = 1   # Group-specific manual override (highest priority)
    GLOBAL_MANUAL = 2  # Global manual override
    CALCULATED = 3     # Calculated by methodology (lowest priority)
```

**Benefits**:
- Type-safe (can't pass invalid values)
- Self-documenting (shows all valid values)
- IDE autocomplete
- Refactor-friendly (rename one place, works everywhere)
- Can add methods and properties to enums

**Usage**:
```python
# Type safety
def update_status(rating: CountryRating, new_status: CountryRatingStatus):
    # Can only pass valid enum values
    rating.status = new_status

# Comparison
if rating.status == CountryRatingStatus.ADOPTED:
    ...

# Access value
priority = rating.source.value  # Returns 1, 2, or 3

# Iteration
for status in CountryRatingStatus:
    print(status.name, status.value)
```

---

### Docstrings

**Principle**: Document all public APIs with comprehensive docstrings.

**Docstring Levels**:

1. **Module-level**: Explain purpose and contents
   ```python
   """
   Country risk rating services.

   This module provides services for managing country risk ratings,
   including retrieval, creation, status changes, and overrides.

   Key services:
   - RiskListService: Main service for rating operations
   """
   ```

2. **Class-level**: Explain class responsibility
   ```python
   class RiskListService:
       """
       Service layer for country risk rating operations.

       Coordinates between rating entities, rating categories, and
       country data. Enforces business rules for rating changes and
       provides query methods for active ratings.

       All methods are static as the service is stateless and uses
       dependency injection for database sessions.
       """
   ```

3. **Function-level**: Describe behavior, parameters, returns, raises
   ```python
   def filter_by_highest_priority(
       objects_list: list[t.Any],
       index_value: str,
       priority_value: str = 'priority'
   ) -> list[t.Any]:
       """
       Filter a list of objects to keep only the highest priority for each unique ID.

       When multiple objects share the same ID (determined by index_value),
       this function keeps only the object with the lowest priority value
       (where lower numeric value = higher priority).

       Args:
           objects_list: List of objects to filter
           index_value: Attribute name to use as unique identifier (e.g., 'id', 'country_id')
           priority_value: Attribute name for priority comparison (default: 'priority')
                          Lower values are treated as higher priority

       Returns:
           List of objects with only the highest priority object for each unique ID.
           Original order may not be preserved.

       Example:
           ratings = [
               Rating(id=1, country='US', priority=2),  # Global override
               Rating(id=2, country='US', priority=1),  # Group override (wins)
               Rating(id=3, country='UK', priority=3),  # Calculation
           ]
           result = filter_by_highest_priority(ratings, 'country', 'priority')
           # Returns: [Rating(id=2), Rating(id=3)]
       """
   ```

4. **Complex Logic**: Inline comments explaining why
   ```python
   def get_active_country_rating(session, group, country):
       # First try ADOPTED status - these are the officially active ratings
       ratings = get_country_ratings(
           session, group, country,
           status_filter=[CountryRatingStatus.ADOPTED]
       )
       if ratings:
           return ratings[0]

       # Fall back to PROPOSED if no ADOPTED rating exists
       # This allows viewing pending changes before approval
       ratings = get_country_ratings(
           session, group, country,
           status_filter=[CountryRatingStatus.PROPOSED]
       )
       return ratings[0] if ratings else None
   ```

**Docstring Format** (Google Style):
```python
def complex_function(
    param1: str,
    param2: int,
    param3: list[str] | None = None
) -> dict[str, t.Any]:
    """
    One-line summary of function.

    More detailed explanation if needed. Can span multiple
    paragraphs and include examples, algorithms, or references.

    Args:
        param1: Description of param1
        param2: Description of param2. If description is long,
               it can wrap to multiple lines with proper indentation
        param3: Optional parameter description

    Returns:
        Description of return value. For complex returns, can include
        structure:
        {
            'key1': Description,
            'key2': Description
        }

    Raises:
        ValueError: When param2 is negative
        ServiceException: When database operation fails

    Examples:
        >>> result = complex_function("test", 42)
        >>> result['key1']
        'expected_value'

    Note:
        Any special considerations, performance characteristics,
        or warnings about usage.
    """
```

---

## Data Management

### ORM Usage

**Principle**: Use an ORM for database abstraction, but understand the SQL it generates.

**Guidelines**:

1. **Model Definition**:
   ```python
   from sqlalchemy import Column, Integer, String, ForeignKey, Index
   from sqlalchemy.orm import relationship

   class CountryRating(AuditableMixin, TimestampMixin, BaseModel):
       """
       ORM model for country_rating table.

       Maps to domain entity: CountryRatingModel
       """
       __tablename__ = 'country_rating'

       # Columns
       id = Column(Integer, primary_key=True)
       country_id = Column(String(2), ForeignKey('country.alpha2'), nullable=False)
       group_id = Column(Integer, ForeignKey('group.id'), nullable=False)
       category = Column(Integer, nullable=False)
       source = Column(Enum(CountryRatingSource), nullable=False)
       status = Column(Enum(CountryRatingStatus), nullable=False)

       # Relationships (lazy loading by default)
       country = relationship('Country', foreign_keys=[country_id])
       group = relationship('Group', foreign_keys=[group_id])

       # Indexes for query performance
       __table_args__ = (
           Index('idx_group_country', 'group_id', 'country_id'),
           Index('idx_status_source', 'status', 'source'),
       )

       # Mapping to/from domain model
       @classmethod
       def from_domain_model(cls, model: CountryRatingModel) -> 'CountryRating':
           """Convert domain model to ORM model."""
           return cls(
               country_id=model.country.alpha2,
               category=model.category,
               ...
           )

       def to_domain_model(self, session) -> CountryRatingModel:
           """Convert ORM model to domain model."""
           return CountryRatingModel(
               country=self.country,
               category=self.category,
               ...
           )
   ```

2. **Eager Loading** (avoid N+1 queries):
   ```python
   from sqlalchemy.orm import joinedload

   # Bad: N+1 queries
   ratings = session.query(CountryRating).all()
   for rating in ratings:
       print(rating.country.name)  # Separate query for each!

   # Good: Single query with join
   ratings = (
       session.query(CountryRating)
       .options(joinedload(CountryRating.country))
       .all()
   )
   for rating in ratings:
       print(rating.country.name)  # No additional queries
   ```

3. **Query Optimization**:
   ```python
   # Use specific columns when you don't need full objects
   country_ids = session.query(CountryRating.country_id).filter(...).all()

   # Use exists() for checking existence
   exists = session.query(CountryRating).filter(...).limit(1).first() is not None

   # Better: Use exists()
   from sqlalchemy import exists
   has_ratings = session.query(exists().where(CountryRating.group_id == group.id)).scalar()
   ```

4. **Bulk Operations**:
   ```python
   # Bulk insert
   session.bulk_insert_mappings(CountryRating, [
       {'country_id': 'US', 'category': 3},
       {'country_id': 'UK', 'category': 2},
   ])

   # Bulk update
   session.query(CountryRating).filter(...).update({
       'status': CountryRatingStatus.REVOKED
   })
   ```

---

### Audit Trail

**Principle**: Track all data changes for compliance and debugging.

**Implementation**: `AuditableMixin` in [core/infrastructure/mixins/audit_mixin.py](core/infrastructure/mixins/audit_mixin.py)

**Features**:
- **Automatic Tracking**: No manual code needed
- **What's Tracked**:
  - Who made the change (user ID)
  - When the change occurred (timestamp)
  - What changed (before/after state)
  - What action (CREATE, UPDATE, DELETE)

**Usage**:
```python
from core.infrastructure.mixins.audit_mixin import AuditableMixin

class CountryRating(AuditableMixin, BaseModel):
    """
    Including AuditableMixin automatically creates audit log entries
    on every insert, update, or delete.
    """
    __tablename__ = 'country_rating'
    ...

# Audit log entry automatically created on save
rating = CountryRating(country_id='US', category=3)
session.add(rating)
session.commit()  # Triggers after_insert event → audit log created

# Audit log captures before/after state on update
rating.category = 4
session.commit()  # Triggers after_update event → logs {category: 3 → 4}
```

**Audit Log Schema**:
```python
class AuditLog(TimestampMixin, BaseModel):
    __tablename__ = 'audit_log'

    user_id = Column(Integer)          # Who made the change
    target_type = Column(String(100))  # Table name
    target_id = Column(Integer)        # Record ID
    action = Column(Enum(ActionTypes)) # CREATE, UPDATE, DELETE
    state_before = Column(JSON)        # Before values (UPDATE/DELETE only)
    state_after = Column(JSON)         # After values (CREATE/UPDATE only)
    created = Column(DateTime)         # When change occurred
```

**Benefits**:
- Regulatory compliance (AML requires audit trails)
- Debugging (who changed what when)
- Data recovery (can reconstruct previous states)
- Security (detect unauthorized changes)

---

### Migration Management

**Principle**: Version control your database schema with migrations.

**Strategy**: Environment-specific migration paths
```
migrations/
  ├── dev/           # Development migrations
  ├── test/          # Test environment migrations
  ├── stg/           # Staging migrations
  └── pro/           # Production migrations (never auto-generated)
```

**Workflow**:

1. **Generate Migration** (Development):
   ```bash
   export APP_CONFIG=dev
   poetry run flask db migrate -m "Add country_rating.priority column"
   # Creates: migrations/dev/versions/abc123_add_country_rating_priority_column.py
   ```

2. **Review Generated Migration**:
   ```python
   def upgrade():
       # Always review generated SQL!
       op.add_column('country_rating',
           sa.Column('priority', sa.Integer(), nullable=True))

       # Add data migration if needed
       op.execute("UPDATE country_rating SET priority = source")

       # Make non-nullable after data migration
       op.alter_column('country_rating', 'priority', nullable=False)

   def downgrade():
       # Ensure downgrade works!
       op.drop_column('country_rating', 'priority')
   ```

3. **Apply Migration**:
   ```bash
   poetry run flask db upgrade
   ```

4. **Promote to Production**:
   ```bash
   # Copy reviewed migration to production path
   cp migrations/dev/versions/abc123_*.py migrations/pro/versions/

   # Apply in production
   export APP_CONFIG=pro
   poetry run flask db upgrade
   ```

**Best Practices**:
- Never auto-generate production migrations
- Test both upgrade and downgrade
- Include data migrations when needed
- Use transactions for safety
- Document breaking changes

---

### Session Management

**Principle**: Properly manage database sessions to prevent leaks and ensure consistency.

**Patterns**:

1. **Request-Scoped Sessions** (Web):
   ```python
   from flask import g

   @app.before_request
   def before_request():
       """Create session at start of request."""
       g.db_session = db.session

   @app.teardown_request
   def teardown_request(exception=None):
       """Clean up session at end of request."""
       if exception:
           g.db_session.rollback()
       g.db_session.remove()
   ```

2. **Context Manager** (Scripts):
   ```python
   from contextlib import contextmanager

   @contextmanager
   def session_scope():
       """Provide a transactional scope around a series of operations."""
       session = Session()
       try:
           yield session
           session.commit()
       except Exception:
           session.rollback()
           raise
       finally:
           session.close()

   # Usage
   with session_scope() as session:
       rating = session.query(CountryRating).get(123)
       rating.category = 4
       # Automatically commits on success, rolls back on exception
   ```

3. **Explicit Commit** (Services):
   ```python
   def create_rating(session, data):
       """Service explicitly commits."""
       rating = CountryRating(**data)
       session.add(rating)
       session.commit()  # Explicit commit
       return rating
   ```

4. **Testing Fixtures**:
   ```python
   @pytest.fixture(scope='function')
   def db_session():
       """Provide clean database session for each test."""
       # Setup
       db.drop_all()
       db.create_all()

       try:
           yield db.session
       finally:
           # Teardown
           db.session.remove()
           db.drop_all()
   ```

**Best Practices**:
- Always commit or rollback explicitly
- Use try/except/finally for cleanup
- Scope sessions appropriately (request, function, test)
- Never share sessions across requests/threads

---

## Security Best Practices

### Defense in Depth

**Principle**: Use multiple layers of security so a failure in one layer doesn't compromise the entire system.

**Security Layers Implemented**:

1. **Transport Layer**:
   - HTTPS enforcement (TLS 1.2+)
   - HSTS headers (force HTTPS)
   - Secure cookies (secure=True, httponly=True)

2. **Application Layer**:
   - CSRF protection on all state-changing operations
   - Content Security Policy (CSP) headers
   - XSS prevention (automatic template escaping)
   - SQL injection prevention (parameterized queries)

3. **Authentication Layer**:
   - Password hashing (bcrypt with appropriate work factor)
   - Password complexity requirements
   - Password history (prevent reuse)
   - Breach checking (HaveIBeenPwned integration)
   - Two-factor authentication (TOTP)

4. **Authorization Layer**:
   - Role-based access control (RBAC)
   - Group-based permissions
   - Blueprint-level access restrictions
   - Resource-level authorization checks

5. **Rate Limiting Layer**:
   - Redis-backed rate limiting
   - Per-endpoint rate limits
   - Account lockout on failed logins
   - API rate limiting

6. **Audit Layer**:
   - Comprehensive change logging
   - User action tracking
   - Failed login monitoring

**Configuration Example**:
```python
# CSRF Protection
csrf = CSRFProtect()
csrf.init_app(app)

# Content Security Policy
talisman.init_app(
    app,
    content_security_policy={
        'default-src': "'self'",
        'script-src': ["'self'", "'nonce-{}'"],  # Nonces for inline scripts
        'style-src': ["'self'", "'unsafe-inline'"],  # Styles allowed inline
        'img-src': ["'self'", 'data:', 'https:'],
    },
    content_security_policy_nonce_in=['script-src'],
)

# Rate Limiting
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=['1000 per hour', '10000 per day'],
    storage_uri='redis://localhost:6379'
)
limiter.init_app(app)

# Apply stricter limits to sensitive endpoints
@app.route('/api/sensitive')
@limiter.limit('10 per minute')
def sensitive_endpoint():
    ...
```

---

### OAuth2 Authentication

**Principle**: Use industry-standard protocols for API authentication.

**Implementation**: Client Credentials Grant (machine-to-machine)

**Flow**:
```
1. Client → Auth Server: POST /oauth/token
   Body: {
     grant_type: 'client_credentials',
     client_id: 'abc123',
     client_secret: 'secret_xyz'
   }

2. Auth Server → Client: {
     access_token: 'eyJ0eXAiOiJKV1QiLCJ...',
     token_type: 'Bearer',
     expires_in: 3600
   }

3. Client → Resource Server: GET /api/v1.0/ratings
   Header: Authorization: Bearer eyJ0eXAiOiJKV1Qi...

4. Resource Server: Validate token → Return data
```

**Implementation**:
```python
from authlib.integrations.flask_oauth2 import AuthorizationServer
from authlib.oauth2.rfc6749 import grants

# Initialize OAuth2 server
auth_server = AuthorizationServer()
auth_server.init_app(
    app,
    query_client=Client.find_client,  # How to look up clients
    save_token=save_token_func        # How to store tokens
)
auth_server.register_grant(grants.ClientCredentialsGrant)

# Protected endpoint
from authlib.integrations.flask_oauth2 import current_token
from functools import wraps

def require_oauth():
    """Decorator to require valid OAuth token."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Token validated automatically by authlib
            if not current_token:
                return {'error': 'Invalid token'}, 401
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@api.route('/ratings')
@require_oauth()
def get_ratings():
    """OAuth-protected API endpoint."""
    ...
```

---

### Password Security

**Principle**: Protect user passwords with multiple layers of security.

**Implemented Protections**:

1. **Hashing** (bcrypt):
   ```python
   from flask_security.utils import hash_password, verify_password

   # Hash password with salt (automatic)
   hashed = hash_password('user_password')
   # Result: $2b$12$KjGQ5... (algorithm$cost$salt$hash)

   # Verify password
   is_valid = verify_password('user_password', hashed)
   ```

2. **Password Complexity** (zxcvbn):
   ```python
   from zxcvbn import zxcvbn

   def validate_password_strength(password: str) -> bool:
       """Require strong passwords using zxcvbn."""
       result = zxcvbn(password)
       # Score: 0 (weak) to 4 (strong)
       return result['score'] >= 3  # Require score 3+
   ```

3. **Breach Checking** (HaveIBeenPwned):
   ```python
   import hashlib
   import requests

   def check_password_breached(password: str) -> bool:
       """Check if password appears in known breaches."""
       # Hash password with SHA-1
       sha1 = hashlib.sha1(password.encode()).hexdigest().upper()
       prefix, suffix = sha1[:5], sha1[5:]

       # Query HIBP API (k-anonymity model)
       response = requests.get(f'https://api.pwnedpasswords.com/range/{prefix}')

       # Check if suffix appears in results
       return suffix in response.text
   ```

4. **Password History** (prevent reuse):
   ```python
   class User(db.Model):
       password_history = Column(JSON)  # ['hash1', 'hash2', 'hash3']

       def set_password(self, new_password: str):
           """Set password, enforcing history."""
           new_hash = hash_password(new_password)

           # Check against history
           if self.password_history:
               for old_hash in self.password_history:
                   if verify_password(new_password, old_hash):
                       raise ValueError('Password was used previously')

           # Store new password
           self.password = new_hash

           # Update history (keep last 5)
           self.password_history = (self.password_history or [])[-4:] + [new_hash]
   ```

**Configuration**:
```python
SECURITY_PASSWORD_HASH = 'bcrypt'
SECURITY_PASSWORD_SALT = os.getenv('PASSWORD_SALT')
SECURITY_PASSWORD_COMPLEXITY_CHECKER = 'zxcvbn'
SECURITY_PASSWORD_CHECK_BREACHED = True
PASSWORD_HISTORY_LENGTH = 5
```

---

### Account Locking

**Principle**: Protect against brute-force attacks with account lockout.

**Implementation**:
```python
class User(db.Model):
    wrong_password_count = Column(Integer, default=0)
    blocked = Column(Boolean, default=False)
    blocked_at = Column(DateTime, nullable=True)

def verify_and_update_password(user: User, password: str) -> bool:
    """Verify password and update wrong password count."""
    WRONG_PASSWORD_THRESHOLD = 10  # Lock after 10 failed attempts

    # Check if account is blocked
    if user.blocked:
        raise ValueError('Account is locked. Contact administrator.')

    # Verify password
    if verify_password(password, user.password):
        # Success: reset counter
        user.wrong_password_count = 0
        db.session.commit()
        return True
    else:
        # Failure: increment counter
        user.wrong_password_count += 1

        # Lock account if threshold exceeded
        if user.wrong_password_count >= WRONG_PASSWORD_THRESHOLD:
            user.blocked = True
            user.blocked_at = dt.datetime.now(dt.timezone.utc)
            # Send notification email
            send_account_locked_email(user)

        db.session.commit()
        return False

def unblock_account(user: User, admin: User):
    """Unblock account (requires admin)."""
    user.blocked = False
    user.wrong_password_count = 0
    user.blocked_at = None
    db.session.commit()

    # Audit log
    logger.info(f'Account {user.email} unblocked by {admin.email}')
```

**Testing**: See [tests/security/test_wrong_password_entry.py](tests/security/test_wrong_password_entry.py)

---

### Role-Based Access Control (RBAC)

**Principle**: Control access based on user roles and groups.

**Implementation**:

1. **Role Definition**:
   ```python
   class Role(db.Model):
       """User role (e.g., admin, analyst, viewer)."""
       name = Column(String(80), unique=True)
       description = Column(String(255))

   class User(db.Model):
       """User with many-to-many relationship to roles."""
       roles = relationship('Role', secondary='user_roles')
       groups = relationship('Group', secondary='user_groups')
   ```

2. **Permission Checking**:
   ```python
   from flask_security import current_user, login_required, roles_required

   @app.route('/admin')
   @login_required
   @roles_required('admin')
   def admin_panel():
       """Only admins can access."""
       ...

   @app.route('/ratings/<group_id>')
   @login_required
   def view_ratings(group_id):
       """Group-based access control."""
       group = Group.query.get(group_id)

       # Check user is member of this group
       if group not in current_user.groups:
           abort(403)  # Forbidden

       ratings = RiskListService.get_active_risk_list(db.session, group)
       return render_template('ratings.html', ratings=ratings)
   ```

3. **Template-Level Permissions**:
   ```jinja2
   {% if current_user.has_role('admin') %}
     <a href="{{ url_for('admin_panel') }}">Admin Panel</a>
   {% endif %}

   {% if group in current_user.groups %}
     <a href="{{ url_for('view_ratings', group_id=group.id) }}">View Ratings</a>
   {% endif %}
   ```

---

### Security Headers

**Principle**: Use HTTP security headers to protect against common attacks.

**Headers Implemented**:
```python
from flask_talisman import Talisman

talisman = Talisman(
    app,
    # Content Security Policy
    content_security_policy={
        'default-src': "'self'",                    # Only load from same origin
        'script-src': ["'self'", "'nonce-{}'"],    # Scripts: self + nonce
        'style-src': ["'self'", "'unsafe-inline'"], # Styles: self + inline
        'img-src': ["'self'", 'data:', 'https:'],  # Images: self + data URIs + HTTPS
        'font-src': ["'self'", 'data:'],           # Fonts: self + data URIs
        'connect-src': ["'self'"],                  # AJAX: same origin only
        'frame-ancestors': ["'none'"],              # Prevent clickjacking
    },
    # Nonces for inline scripts (prevents XSS)
    content_security_policy_nonce_in=['script-src'],

    # Force HTTPS
    force_https=True,

    # HSTS (HTTP Strict Transport Security)
    strict_transport_security=True,
    strict_transport_security_max_age=31536000,  # 1 year
    strict_transport_security_include_subdomains=True,

    # Prevent MIME sniffing
    x_content_type_options=True,

    # XSS Protection (legacy browsers)
    x_xss_protection=True,
)
```

**Using Nonces for Inline Scripts**:
```jinja2
{# Template: auto-inject CSP nonce #}
<script nonce="{{ csp_nonce() }}">
  // Inline JavaScript allowed via nonce
  console.log('This is safe');
</script>
```

---

## Testing Practices

### Comprehensive Test Coverage

**Principle**: Test all code paths, especially business logic and security features.

**Test Organization**:
```
tests/
  ├── conftest.py              # Shared fixtures
  ├── calculations/            # Business logic tests
  ├── security/                # Security feature tests
  │   ├── test_wrong_password_entry.py
  │   ├── test_password_complexity.py
  │   └── test_csrf_protection.py
  ├── public_api/              # API contract tests
  ├── risklist_api/            # Risk list API tests
  ├── user_api/                # User management API tests
  ├── rating_change/           # Rating change workflow tests
  └── user_indexes/            # Database integrity tests
```

**Coverage Goals**:
- **Minimum Overall**: 80%
- **Critical Business Logic**: 95%+
- **Security Features**: 100%

**Running Coverage**:
```bash
# Run tests with coverage
poetry run coverage run -m pytest

# Generate report
poetry run coverage report

# HTML report for detailed view
poetry run coverage html
open htmlcov/index.html
```

---

### Fixture-Based Testing

**Principle**: Use fixtures to create reusable test setup and teardown logic.

**Fixture Scopes**:

1. **Module Scope** (expensive setup, shared across tests):
   ```python
   @pytest.fixture(scope='module')
   def init_app():
       """Create application instance once per test module."""
       app = create_app(config_class=TestConfig)
       ctx = app.app_context()
       ctx.push()

       yield app

       ctx.pop()
   ```

2. **Function Scope** (isolated state per test):
   ```python
   @pytest.fixture(scope='function')
   def init_generic_db():
       """
       Provide clean database for each test.

       Ensures test isolation - changes in one test
       don't affect others.
       """
       # Setup: create fresh database
       _db.drop_all()
       _db.create_all()

       # Seed with test data
       create_roles_users(security, _db)
       create_api_client(_db)
       create_default_crm(_db)

       try:
           yield _db
       finally:
           # Teardown: clean up
           _db.session.remove()
           _db.drop_all()
   ```

3. **Fixture Dependencies**:
   ```python
   @pytest.fixture
   def test_client(init_app):
       """Test client depends on app fixture."""
       return init_app.test_client()

   @pytest.fixture
   def authenticated_client(test_client, init_generic_db):
       """Authenticated client depends on client + database."""
       login(test_client, valid_user)
       return test_client
   ```

**Using Fixtures**:
```python
def test_create_rating(test_client, init_generic_db):
    """Test rating creation."""
    # Fixtures injected automatically
    response = test_client.post('/ratings', data={...})
    assert response.status_code == 201

    # Database changes isolated to this test
    rating = CountryRating.query.first()
    assert rating.category == 3
```

---

### Integration Testing

**Principle**: Test complete workflows, not just individual functions.

**Integration Test Example**:
```python
def test_rating_change_workflow(authenticated_client, init_generic_db):
    """
    Test complete rating change workflow.

    Steps:
    1. User submits rating change
    2. Change is in PROPOSED status
    3. Admin reviews change
    4. Change is ADOPTED
    5. Audit log is created
    6. Users in group see updated rating
    """
    # 1. Submit rating change
    response = authenticated_client.post('/api/rating-changes', json={
        'country': 'US',
        'new_category': 4,
        'rationale': 'Increased risk indicators'
    })
    assert response.status_code == 201
    change_id = response.json['id']

    # 2. Verify PROPOSED status
    change = RatingChange.query.get(change_id)
    assert change.status == RatingChangeStatus.PROPOSED

    # 3. Admin adopts change
    login(authenticated_client, admin_user)
    response = authenticated_client.post(f'/api/rating-changes/{change_id}/adopt')
    assert response.status_code == 200

    # 4. Verify ADOPTED status
    change = RatingChange.query.get(change_id)
    assert change.status == RatingChangeStatus.ADOPTED

    # 5. Verify audit log created
    audit_logs = AuditLog.query.filter_by(
        target_type='rating_change',
        target_id=change_id
    ).all()
    assert len(audit_logs) >= 2  # Creation + adoption

    # 6. Verify rating visible to users
    login(authenticated_client, regular_user)
    response = authenticated_client.get('/api/ratings?country=US')
    assert response.json['category'] == 4
```

**Benefits of Integration Tests**:
- Catch integration bugs unit tests miss
- Verify complete user workflows work
- Test security boundaries
- Ensure database transactions work correctly

---

### Test Isolation

**Principle**: Each test should be independent - one test's changes shouldn't affect others.

**Isolation Techniques**:

1. **Database Isolation** (function-scoped fixtures):
   ```python
   @pytest.fixture(scope='function')
   def db_session():
       """Each test gets a clean database."""
       db.drop_all()
       db.create_all()

       yield db.session

       db.session.remove()
       db.drop_all()  # Clean slate for next test
   ```

2. **Transaction Rollback** (faster alternative):
   ```python
   @pytest.fixture(scope='function')
   def db_session():
       """Rollback after each test instead of drop/create."""
       connection = db.engine.connect()
       transaction = connection.begin()
       session = db.create_scoped_session(
           options={'bind': connection, 'binds': {}}
       )

       yield session

       transaction.rollback()
       connection.close()
       session.remove()
   ```

3. **Authentication Cleanup**:
   ```python
   @pytest.fixture
   def authenticated_client(test_client):
       """Ensure logout after test."""
       login(test_client, valid_user)

       yield test_client

       logout(test_client)  # Clean up session
   ```

4. **File System Cleanup**:
   ```python
   import tempfile
   import shutil

   @pytest.fixture
   def temp_upload_dir():
       """Temporary directory for file uploads."""
       temp_dir = tempfile.mkdtemp()

       yield temp_dir

       shutil.rmtree(temp_dir)  # Clean up files
   ```

---

### Dedicated Test Config

**Principle**: Use a separate configuration for testing to avoid side effects.

**Test Configuration**:
```python
class TestConfig(BaseConfig):
    """Configuration for testing environment."""

    # Disable features that make testing harder
    TESTING = True
    WTF_CSRF_ENABLED = False  # Disable CSRF for easier testing

    # In-memory or separate test database
    SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:@localhost/compass_test'

    # Disable external services
    MAIL_SUPPRESS_SEND = True  # Don't send real emails

    # Speed up password hashing (faster tests)
    SECURITY_PASSWORD_HASH = 'plaintext'  # ONLY for testing!

    # Disable rate limiting (test freely)
    RATELIMIT_ENABLED = False

    # Simple 2FA secrets for testing
    SECURITY_TOTP_SECRETS = {'1': 'test_secret_key'}
```

**Using Test Config**:
```python
@pytest.fixture(scope='module')
def init_app():
    """Create app with test configuration."""
    app = create_app(
        config_class=TestConfig,
        config_overrides={
            'CUSTOM_SETTING': 'test_value'  # Test-specific override
        }
    )
    ...
```

---

## Code Quality

### Linting

**Principle**: Use automated tools to enforce code style and catch potential bugs.

**Tool**: Ruff (modern, fast Python linter)

**Configuration** ([pyproject.toml](pyproject.toml)):
```toml
[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.format]
quote-style = "single"              # Enforce single quotes
indent-style = "space"
docstring-code-format = true        # Format code in docstrings

[tool.ruff.lint]
select = [
    "E",    # pycodestyle errors
    "F",    # pyflakes
    "I",    # isort (import sorting)
    "N",    # pep8-naming
    "UP",   # pyupgrade
    "B",    # flake8-bugbear
    "C4",   # flake8-comprehensions
    "SIM",  # flake8-simplify
]

ignore = [
    "E501",  # Line too long (handled by formatter)
]

[tool.ruff.lint.per-file-ignores]
"__init__.py" = ["F401"]  # Allow unused imports in __init__.py
"tests/*" = ["S101"]      # Allow assert in tests
```

**Usage**:
```bash
# Check for issues
poetry run ruff check .

# Auto-fix issues
poetry run ruff check --fix .

# Format code
poetry run ruff format .

# Check specific files
poetry run ruff check core/crm/services.py
```

**CI Integration**:
```yaml
# .github/workflows/ci.yml
- name: Lint with ruff
  run: |
    poetry run ruff check .
    poetry run ruff format --check .
```

---

### Type Checking

**Principle**: Use static type checking to catch type errors before runtime.

**Tool**: MyPy

**Configuration** ([pyproject.toml](pyproject.toml)):
```toml
[tool.mypy]
python_version = "3.11"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = false      # Gradually enable
check_untyped_defs = true          # Check functions with some types
disable_error_code = "import-untyped"  # Allow untyped third-party

# Pydantic plugin for better Pydantic model checking
plugins = ["pydantic.mypy"]

# Per-module configuration
[[tool.mypy.overrides]]
module = "core.crm.*"
disallow_untyped_defs = true       # Enforce full typing in core domain

[[tool.mypy.overrides]]
module = "tests.*"
disable_error_code = ["arg-type", "assignment"]  # Relaxed for tests
```

**Usage**:
```bash
# Type check entire project
poetry run mypy .

# Check specific module
poetry run mypy core/crm/

# Generate HTML report
poetry run mypy --html-report mypy-report .
```

**Gradual Typing Strategy**:
1. Start with `check_untyped_defs = true` (check typed functions)
2. Add types to new code (100% coverage for new files)
3. Gradually add types to existing code
4. Enable `disallow_untyped_defs` per module when ready
5. Eventually enable strict mode

---

### Dependency Management

**Principle**: Use a dependency manager to ensure reproducible builds.

**Tool**: Poetry

**Benefits**:
- **Lock File**: Exact versions for reproducibility
- **Dependency Resolution**: Handles conflicts automatically
- **Separate Dev Dependencies**: Keep production lean
- **Virtual Environment Management**: Isolated environments

**Usage**:
```bash
# Install dependencies
poetry install

# Add production dependency
poetry add flask-security

# Add dev dependency
poetry add --group dev pytest

# Update dependencies
poetry update

# Show dependency tree
poetry show --tree

# Export requirements.txt (for compatibility)
poetry export -f requirements.txt --output requirements.txt
```

**Dependency Groups**:
```toml
[tool.poetry.dependencies]
python = "^3.11"
flask = ">=2.3"
sqlalchemy = "<2"
# ... production dependencies

[tool.poetry.group.dev.dependencies]
pytest = "^7.4.0"
coverage = "^7.2.7"
ruff = ">0.5"
mypy = "^1.0"
# ... development-only dependencies
```

**Security Updates**:
```bash
# Check for security vulnerabilities
poetry show --outdated

# Update specific package
poetry update cryptography

# Update all packages
poetry update
```

---

### Error Handling

**Principle**: Create domain-specific exceptions for better error handling and debugging.

**Exception Hierarchy**:
```python
# Base exception for application
class AppException(Exception):
    """Base exception for application errors."""
    pass

# Domain-specific exceptions
class ServiceException(AppException):
    """Exception in service layer (business logic errors)."""
    pass

class CountryRatingException(AppException):
    """Exception related to country rating operations."""
    pass

class ValidationException(AppException):
    """Data validation error."""
    def __init__(self, field: str, message: str):
        self.field = field
        self.message = message
        super().__init__(f'{field}: {message}')
```

**Usage in Business Logic**:
```python
class CountryRatingModel:
    def adopt(self, effective_date: dt.date) -> None:
        """Adopt this rating."""
        if self.status not in [CountryRatingStatus.NEW, CountryRatingStatus.PROPOSED]:
            # Raise domain-specific exception with clear message
            raise CountryRatingException(
                f'Cannot adopt rating with status {self.status}. '
                f'Only NEW or PROPOSED ratings can be adopted.'
            )
        self.status = CountryRatingStatus.ADOPTED
        self.effective_from = effective_date
```

**Exception Handling in Views**:
```python
@app.route('/ratings/<int:id>/adopt', methods=['POST'])
def adopt_rating(id):
    try:
        rating = RiskListService.get_rating_by_id(db.session, id)
        rating.adopt(dt.datetime.now(dt.timezone.utc).date())
        db.session.commit()
        flash('Rating adopted successfully', 'success')
        return redirect(url_for('ratings_list'))

    except CountryRatingException as e:
        # Domain exception - show user-friendly message
        flash(str(e), 'error')
        return redirect(url_for('rating_detail', id=id)), 400

    except ServiceException as e:
        # Service layer error
        flash(f'Operation failed: {e}', 'error')
        return redirect(url_for('ratings_list')), 500

    except Exception as e:
        # Unexpected error - log and show generic message
        logger.exception(f'Unexpected error adopting rating {id}')
        flash('An unexpected error occurred', 'error')
        return redirect(url_for('ratings_list')), 500
```

**Global Error Handlers**:
```python
@app.errorhandler(ValidationException)
def handle_validation_error(e):
    """Handle validation errors."""
    return {
        'error': 'Validation failed',
        'field': e.field,
        'message': e.message
    }, 400

@app.errorhandler(ServiceException)
def handle_service_error(e):
    """Handle service layer errors."""
    logger.error(f'Service error: {e}')
    return {'error': str(e)}, 500

@app.errorhandler(500)
def handle_internal_error(e):
    """Handle unexpected errors."""
    logger.exception('Internal server error')
    return {'error': 'Internal server error'}, 500
```

---

### Logging

**Principle**: Use structured logging to understand application behavior and debug issues.

**Logger Setup**:
```python
import logging

# Create logger per module
logger = logging.getLogger(__name__)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler()  # Console output
    ]
)
```

**Log Levels**:
```python
# DEBUG: Detailed information for diagnosing problems
logger.debug(f'Processing rating for country {country.alpha2}')

# INFO: Confirmation that things are working as expected
logger.info(f'User {user.email} logged in successfully')

# WARNING: Something unexpected happened, but application continues
logger.warning(f'Multiple active ratings found for {country.name} in group {group.name}')

# ERROR: Serious problem, function cannot complete
logger.error(f'Failed to adopt rating {rating.id}: {e}')

# CRITICAL: System may not be able to continue
logger.critical('Database connection lost')
```

**Structured Logging**:
```python
# Include context in log messages
logger.info(
    'Rating created',
    extra={
        'user_id': user.id,
        'country': country.alpha2,
        'group_id': group.id,
        'category': category,
        'source': source.name
    }
)

# Use exception logging for stack traces
try:
    risky_operation()
except Exception as e:
    logger.exception('Operation failed')  # Includes full stack trace
```

**Avoid** `print()` **in Production Code**:
```python
# ❌ Bad: print statement
print(f'Processing user {user.id}')

# ✅ Good: logging
logger.info(f'Processing user {user.id}')
```

---

### Single Responsibility Principle

**Principle**: Each class/function should have one reason to change.

**Examples**:

1. **Service Classes**:
   ```python
   # ❌ Bad: Service doing too much
   class UserService:
       def create_user_and_send_email_and_log(self, data):
           user = User(**data)
           db.session.add(user)
           db.session.commit()
           send_welcome_email(user.email)  # Email responsibility
           logger.info(f'User created: {user.id}')  # Logging responsibility
           return user

   # ✅ Good: Separate responsibilities
   class UserService:
       def create_user(self, data):
           """Single responsibility: user creation."""
           user = User(**data)
           db.session.add(user)
           db.session.commit()
           return user

   class UserRegistrationService:
       def register_user(self, data):
           """Orchestrate registration workflow."""
           user = UserService.create_user(data)
           EmailService.send_welcome_email(user)
           logger.info(f'User registered: {user.id}')
           return user
   ```

2. **Functions**:
   ```python
   # ❌ Bad: Function doing multiple things
   def process_and_save_rating(country, category, group):
       # Validation
       if category < 1 or category > 5:
           raise ValueError('Invalid category')

       # Business logic
       rating = CountryRating(country=country, category=category)

       # Data access
       db.session.add(rating)
       db.session.commit()

       # Notification
       send_notification(group, f'Rating updated for {country}')

       return rating

   # ✅ Good: Separate concerns
   def validate_category(category: int) -> None:
       """Validate category value."""
       if category < 1 or category > 5:
           raise ValueError('Category must be between 1 and 5')

   def create_rating(country: Country, category: int) -> CountryRating:
       """Create rating entity."""
       validate_category(category)
       return CountryRating(country=country, category=category)

   def save_rating(rating: CountryRating) -> CountryRating:
       """Persist rating to database."""
       db.session.add(rating)
       db.session.commit()
       return rating

   def notify_rating_change(group: Group, country: Country) -> None:
       """Send notification about rating change."""
       send_notification(group, f'Rating updated for {country.name}')

   def process_rating_update(country, category, group):
       """Orchestrate rating update workflow."""
       rating = create_rating(country, category)
       saved_rating = save_rating(rating)
       notify_rating_change(group, country)
       return saved_rating
   ```

---

## Development Workflow

### Environment Variables

**Principle**: Use environment variables for configuration, never hardcode secrets.

**Configuration Selection**:
```bash
# Development
export APP_CONFIG=dev
python wsgi.py

# Testing
export APP_CONFIG=test
pytest

# Staging
export APP_CONFIG=stg
gunicorn wsgi:app

# Production
export APP_CONFIG=pro
gunicorn wsgi:app --workers 4
```

**Environment-Specific Settings**:
```python
import os

class Config:
    """Base configuration."""
    APP_CONFIG = os.getenv('APP_CONFIG', 'dev')

class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:@localhost/compass_dev'

class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URI')  # From environment
    SECRET_KEY = os.getenv('SECRET_KEY')                 # Never hardcode!

    # Validate required environment variables
    @classmethod
    def validate(cls):
        required = ['DATABASE_URI', 'SECRET_KEY', 'REDIS_URL']
        missing = [var for var in required if not os.getenv(var)]
        if missing:
            raise ValueError(f'Missing required environment variables: {missing}')

# Select config based on APP_CONFIG
config_map = {
    'dev': DevelopmentConfig,
    'test': TestConfig,
    'pro': ProductionConfig,
}

config_class = config_map.get(os.getenv('APP_CONFIG', 'dev'))
```

**Environment File** (`.env`):
```bash
# Never commit .env to git!
APP_CONFIG=dev
DATABASE_URI=mysql+pymysql://user:pass@localhost/db
SECRET_KEY=super-secret-key-here
REDIS_URL=redis://localhost:6379
```

**Loading Environment Variables**:
```python
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# Now environment variables are available
database_uri = os.getenv('DATABASE_URI')
```

---

### CLI Tools

**Principle**: Provide command-line tools for administrative and data management tasks.

**CLI Structure**:
```python
# cli/cli.py
import click
from flask import Flask
from web.application import create_app, db

@click.group()
@click.pass_context
def cli(ctx):
    """CLI tool for Compass application."""
    ctx.obj = create_app()

@cli.command()
@click.pass_obj
def create_db(app):
    """Create database tables."""
    with app.app_context():
        db.create_all()
        click.echo('Database created successfully')

@cli.command()
@click.argument('email')
@click.argument('password')
@click.pass_obj
def create_user(app, email, password):
    """Create a new user."""
    with app.app_context():
        user = User(email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo(f'User {email} created successfully')

@cli.command()
@click.option('--group-id', type=int, required=True)
@click.option('--country', required=True)
@click.pass_obj
def show_rating(app, group_id, country):
    """Show current rating for a country in a group."""
    with app.app_context():
        group = Group.query.get(group_id)
        country_obj = Country.query.filter_by(alpha2=country).first()

        rating = RiskListService.get_active_country_rating(
            db.session, group, country_obj
        )

        if rating:
            click.echo(f'{country}: Category {rating.category} ({rating.source.name})')
        else:
            click.echo(f'No rating found for {country}')

if __name__ == '__main__':
    cli()
```

**Usage**:
```bash
# Create database
./cli/cli.py create-db

# Create user
./cli/cli.py create-user admin@example.com password123

# Show rating
./cli/cli.py show-rating --group-id=1 --country=US
```

---

### Version Control

**Principle**: Keep sensitive data and build artifacts out of version control.

**.gitignore** ([.gitignore](.gitignore)):
```gitignore
# Python
*.pyc
__pycache__/
*.so
*.egg-info/

# Virtual environments
env/
venv/
.venv/

# IDE
.vscode/
.idea/
*.swp

# Environment files (contain secrets!)
.env
.env.local
.env.production

# Configuration (may contain secrets)
config/

# Database
*.db
*.sqlite

# Migrations (environment-specific)
migrations/

# Build artifacts
dist/
build/
*.egg-info/

# Test artifacts
.coverage
htmlcov/
.pytest_cache/

# Logs
*.log
logs/

# User-uploaded files
web/static/uploads/
web/static/pdf_reports/

# OS files
.DS_Store
Thumbs.db
```

**What to Commit**:
- ✅ Source code
- ✅ Configuration templates (without secrets)
- ✅ Documentation
- ✅ Tests
- ✅ Requirements/dependency files
- ✅ CI/CD configuration

**What NOT to Commit**:
- ❌ Secrets (passwords, API keys, tokens)
- ❌ Environment-specific configuration
- ❌ User-uploaded files
- ❌ Build artifacts
- ❌ Database files
- ❌ Log files

---

### Documentation

**Principle**: Maintain documentation for onboarding and knowledge sharing.

**Documentation Levels**:

1. **README.md** - Project overview, quick start
   ```markdown
   # Compass AML System

   ## Quick Start
   ```bash
   poetry install
   export APP_CONFIG=dev
   poetry run python wsgi.py
   ```

   ## Architecture
   See [CLAUDE.md](CLAUDE.md) for detailed architecture documentation.
   ```

2. **CLAUDE.md** ([CLAUDE.md](CLAUDE.md)) - Architecture and development guide
   - Application structure
   - Key patterns used
   - Development commands
   - Configuration guide

3. **CODING_PRACTICE.md** (this file) - Coding standards
   - Design patterns
   - Best practices
   - Code examples

4. **API Documentation** - API contracts (OpenAPI/Swagger)
   ```yaml
   openapi: 3.0.0
   info:
     title: Compass API
     version: 1.0.0
   paths:
     /api/v1.0/ratings:
       get:
         summary: Get country ratings
         ...
   ```

5. **Inline Documentation** - Code comments and docstrings
   ```python
   def complex_algorithm(data):
       """
       Detailed explanation of algorithm.

       Algorithm:
       1. Step one explanation
       2. Step two explanation
       ...
       """
   ```

---

## Language-Specific Practices

### Import Organization

**Principle**: Organize imports in a standard order for consistency.

**Import Order**:
1. Standard library imports
2. Related third-party imports
3. Local application imports

**Example**:
```python
# 1. Standard library
import datetime as dt
import logging
import typing as t
from pathlib import Path

# 2. Third-party libraries
from flask import Flask, request, jsonify
from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship
import pandas as pd

# 3. Local application
from web.user.models import Group, User
from core.infrastructure.risk_data_models import Country
from core.utils import ServiceException
from .entities import CountryRatingModel
```

**Grouping**:
```python
# Related imports grouped together
from flask import (
    Flask,
    request,
    jsonify,
    render_template,
    redirect,
    url_for,
)

# Specific imports for readability
from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship, joinedload
```

**Aliases**:
```python
# Standard aliases used consistently
import datetime as dt           # Always 'dt'
import typing as t              # Always 't'
import numpy as np              # Always 'np'
import pandas as pd             # Always 'pd'
```

---

### Static Methods vs Instance Methods

**When to Use Static Methods**:
```python
class RiskListService:
    @staticmethod
    def get_active_country_rating(session, group, country):
        """
        Static method: no instance state needed.

        Use when:
        - Function is related to class conceptually
        - No instance variables needed
        - Function is stateless
        """
        ...
```

**When to Use Instance Methods**:
```python
class RiskListService:
    def __init__(self, session):
        """Instance method approach with dependency injection."""
        self.session = session

    def get_active_country_rating(self, group, country):
        """
        Instance method: uses instance state (self.session).

        Use when:
        - Need to share state across methods
        - Want to inject dependencies
        - Testing requires mocking
        """
        return self.session.query(...).filter(...).first()
```

**Class Methods**:
```python
class CountryRating:
    @classmethod
    def from_domain_model(cls, model: CountryRatingModel):
        """
        Class method: returns instance of class.

        Use for:
        - Factory methods
        - Alternative constructors
        """
        return cls(
            country_id=model.country.alpha2,
            category=model.category,
            ...
        )
```

---

### Property Decorators

**Principle**: Use properties for computed attributes and validation.

**Read-Only Properties**:
```python
@dataclass
class CountryRatingModel:
    source: CountryRatingSource
    status: CountryRatingStatus

    @property
    def priority(self) -> int:
        """
        Computed priority based on source.

        Read-only (no setter) - priority is derived, not stored.
        """
        return self.source.value

    @property
    def is_active(self) -> bool:
        """Check if rating is currently active."""
        return self.status == CountryRatingStatus.ADOPTED

    @property
    def is_calculated(self) -> bool:
        """Check if rating was calculated (not manual)."""
        return self.source == CountryRatingSource.CALCULATED
```

**Properties with Setters** (validation):
```python
class User:
    def __init__(self):
        self._email = None

    @property
    def email(self) -> str:
        """Get email address."""
        return self._email

    @email.setter
    def email(self, value: str) -> None:
        """
        Set email address with validation.

        Raises:
            ValueError: If email format is invalid
        """
        if '@' not in value:
            raise ValueError('Invalid email format')
        self._email = value.lower()  # Normalize
```

**Cached Properties**:
```python
from functools import cached_property

class ExpensiveComputation:
    @cached_property
    def expensive_result(self):
        """
        Computed once and cached.

        Use for expensive computations that don't change.
        """
        return self._compute_something_expensive()
```

---

### Context Managers

**Principle**: Use context managers for resource management (files, connections, locks).

**Built-in Context Managers**:
```python
# File handling
with open('file.txt', 'r') as f:
    content = f.read()
# File automatically closed

# Database transactions
with session_scope() as session:
    rating = session.query(CountryRating).get(123)
    rating.category = 4
    # Automatically commits on success, rolls back on exception
```

**Custom Context Manager** (class-based):
```python
class DatabaseTransaction:
    """Context manager for database transactions."""

    def __init__(self, session):
        self.session = session

    def __enter__(self):
        """Enter context: return session."""
        return self.session

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit context: commit or rollback."""
        if exc_type is None:
            self.session.commit()
        else:
            self.session.rollback()
        return False  # Propagate exception

# Usage
with DatabaseTransaction(db.session) as session:
    rating = CountryRating(...)
    session.add(rating)
    # Commits automatically
```

**Custom Context Manager** (function-based):
```python
from contextlib import contextmanager

@contextmanager
def session_scope():
    """Provide transactional scope."""
    session = Session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

# Usage
with session_scope() as session:
    rating = session.query(CountryRating).get(123)
    rating.category = 4
```

---

### Abstract Base Classes

**Principle**: Use ABCs to define contracts for subclasses.

**Defining Abstract Interface**:
```python
import abc

class ChangeStrategyAbstract(abc.ABC):
    """
    Abstract base class for rating change strategies.

    All concrete strategies must implement the process() method.
    """

    @abc.abstractmethod
    def process(
        self,
        db_session,
        country_alpha2: str,
        group_id: int,
        effective_date: dt.date,
        change_detail: dict,
        new_ratings: list[dict],
        author: User,
    ) -> None:
        """
        Process a rating change according to this strategy.

        Abstract method: must be implemented by subclasses.
        """
        ...

    def validate(self, change_detail: dict) -> bool:
        """
        Concrete method: shared validation logic.

        Subclasses can override if needed.
        """
        return 'country' in change_detail and 'category' in change_detail
```

**Implementing Concrete Strategy**:
```python
class CalcOnlyStrategy(ChangeStrategyAbstract):
    """Pure calculation strategy - no manual overrides."""

    def process(
        self,
        db_session,
        country_alpha2: str,
        group_id: int,
        effective_date: dt.date,
        change_detail: dict,
        new_ratings: list[dict],
        author: User,
    ) -> None:
        """Implement process for calculation-only changes."""
        # Must provide implementation or Python raises TypeError
        country = self.get_country(db_session, country_alpha2)
        group = self.get_group(db_session, group_id)

        # Calculation-specific logic
        calculated_rating = self._calculate_rating(country, new_ratings)

        # Save rating
        RiskListService.create_rating(
            session=db_session,
            country=country,
            new_category=calculated_rating,
            source=CountryRatingSource.CALCULATED,
            ...
        )
```

**Benefits**:
- Enforces interface compliance (can't instantiate without implementing abstract methods)
- Documents expected interface
- Enables polymorphism (treat all strategies the same)
- Catches errors at instantiation, not at runtime

---

## API Design

### RESTful API Structure

**Principle**: Design APIs around resources, use HTTP methods appropriately.

**Resource-Oriented URLs**:
```
# Collections
GET    /api/v1.0/ratings           # List all ratings
POST   /api/v1.0/ratings           # Create new rating

# Individual resources
GET    /api/v1.0/ratings/123       # Get rating 123
PUT    /api/v1.0/ratings/123       # Update rating 123
DELETE /api/v1.0/ratings/123       # Delete rating 123

# Nested resources
GET    /api/v1.0/groups/5/ratings  # Ratings for group 5
POST   /api/v1.0/groups/5/ratings  # Create rating in group 5

# Actions (when needed)
POST   /api/v1.0/ratings/123/adopt # Adopt rating (state change)
POST   /api/v1.0/ratings/123/revoke # Revoke rating (state change)
```

**HTTP Methods**:
- **GET** - Retrieve resource(s), idempotent, no side effects
- **POST** - Create new resource, not idempotent
- **PUT** - Update entire resource, idempotent
- **PATCH** - Partial update, not always idempotent
- **DELETE** - Remove resource, idempotent

**Response Format**:
```python
# Success (200 OK)
{
    "data": {
        "id": 123,
        "country": "US",
        "category": 3,
        "source": "CALCULATED"
    }
}

# Collection (200 OK)
{
    "data": [
        {"id": 123, "country": "US", ...},
        {"id": 124, "country": "UK", ...}
    ],
    "meta": {
        "total": 45,
        "page": 1,
        "per_page": 20
    }
}

# Created (201 Created)
{
    "data": {"id": 125, ...},
    "message": "Rating created successfully"
}

# Error (400 Bad Request)
{
    "error": "Validation failed",
    "details": {
        "category": "Must be between 1 and 5"
    }
}

# Error (404 Not Found)
{
    "error": "Rating not found",
    "id": 999
}
```

**Versioning**:
```python
# URL versioning (preferred for this project)
/api/v1.0/ratings
/api/v2.0/ratings

# Header versioning (alternative)
GET /api/ratings
Accept: application/vnd.api+json; version=1
```

---

### Blueprint Organization

**Principle**: Organize routes into blueprints by feature/domain.

**Blueprint Structure**:
```python
# web/crm/views.py
from flask import Blueprint

riskmodel_app = Blueprint(
    'riskmodel_app',
    __name__,
    url_prefix='/crm',
    template_folder='templates'
)

@riskmodel_app.route('/ratings')
def ratings_list():
    """List all ratings."""
    ...

@riskmodel_app.route('/ratings/<int:id>')
def rating_detail(id):
    """View single rating."""
    ...

@riskmodel_app.route('/ratings/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit_rating(id):
    """Edit rating."""
    ...
```

**Blueprint Registration**:
```python
# web/application.py
def create_app(config_class=DefaultConfig):
    app = Flask(__name__)

    # Register blueprints
    from web.public.views import public_site
    app.register_blueprint(public_site)

    from web.crm.views import riskmodel_app
    app.register_blueprint(riskmodel_app)

    from web.api.routes import public_api_app
    app.register_blueprint(public_api_app)

    return app
```

**Blueprints in This Project**:
- `public_site` (`/`) - Public pages, landing page
- `riskmodel_app` (`/crm`) - Customer risk management UI
- `feed_app` (`/feed`) - News feed functionality
- `user_app` (`/users`) - User management
- `export_app` (`/export`) - Data export features
- `analysis_manager_app` (`/analysis`) - Risk analysis tools
- `public_api_app` (`/api/v1.0`) - External API

**Benefits**:
- Modular code organization
- Easy to disable/enable features
- Clear URL structure
- Can extract to microservices later

---

### CORS Configuration

**Principle**: Control which origins can access your API.

**Selective CORS**:
```python
from flask_cors import CORS

# Option 1: Enable CORS for specific routes
CORS(app, resources={
    r'/api/*': {
        'origins': ['https://trusted-domain.com'],
        'methods': ['GET', 'POST'],
        'allow_headers': ['Content-Type', 'Authorization']
    }
})

# Option 2: Enable CORS for all routes (development only!)
if app.config['DEBUG']:
    CORS(app, resources={r'/*': {'origins': '*'}})
```

**Dynamic CORS** (per-request):
```python
@app.after_request
def add_cors_headers(response):
    """Add CORS headers based on origin."""
    origin = request.headers.get('Origin')

    # Whitelist of allowed origins
    allowed_origins = [
        'https://app.example.com',
        'https://admin.example.com'
    ]

    if origin in allowed_origins:
        response.headers['Access-Control-Allow-Origin'] = origin
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
        response.headers['Access-Control-Allow-Credentials'] = 'true'

    return response
```

---

### Rate Limiting

**Principle**: Protect APIs from abuse with rate limiting.

**Rate Limit Strategies**:

1. **Global Default**:
   ```python
   from flask_limiter import Limiter
   from flask_limiter.util import get_remote_address

   limiter = Limiter(
       key_func=get_remote_address,  # Limit by IP address
       default_limits=['1000 per hour', '10000 per day'],
       storage_uri='redis://localhost:6379'
   )
   limiter.init_app(app)
   ```

2. **Per-Endpoint Limits**:
   ```python
   @app.route('/api/expensive-operation')
   @limiter.limit('10 per minute')
   def expensive_operation():
       """Stricter limit for expensive operations."""
       ...

   @app.route('/api/login', methods=['POST'])
   @limiter.limit('5 per minute')
   def login():
       """Prevent brute-force login attempts."""
       ...
   ```

3. **Exempt Certain Routes**:
   ```python
   # Exempt entire blueprint
   limiter.exempt(public_site)

   # Exempt specific route
   @app.route('/api/status')
   @limiter.exempt
   def status():
       """Health check endpoint - no rate limit."""
       return {'status': 'ok'}
   ```

4. **Dynamic Limits** (by user role):
   ```python
   def rate_limit_by_role():
       """Dynamic rate limit based on user role."""
       if current_user.has_role('premium'):
           return '10000 per hour'
       else:
           return '1000 per hour'

   @app.route('/api/data')
   @limiter.limit(rate_limit_by_role)
   def get_data():
       ...
   ```

**Rate Limit Response**:
```json
HTTP/1.1 429 Too Many Requests
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1640000000
Retry-After: 3600

{
    "error": "Rate limit exceeded",
    "retry_after": 3600
}
```

---

## Preferred Libraries & Technologies

This section documents the libraries and technologies chosen for this project, along with rationale for their selection.

### Core Framework

**Flask** (`>=2.3`)
- **Purpose**: Web framework
- **Why Chosen**:
  - Lightweight and flexible (micro-framework)
  - Easy to understand and debug
  - Excellent ecosystem of extensions
  - Suitable for both APIs and web UIs
  - Application factory pattern support
- **Alternatives Considered**: Django (too opinionated), FastAPI (async not needed)

**Gunicorn** (`^23.0.0`)
- **Purpose**: WSGI HTTP server for production
- **Why Chosen**:
  - Production-ready and battle-tested
  - Good performance with multiple workers
  - Compatible with Flask
- **Usage**: `gunicorn wsgi:app --workers 4`

### Database & ORM

**SQLAlchemy** (`<2`)
- **Purpose**: ORM and database toolkit
- **Why Chosen**:
  - Mature and well-documented
  - Powerful query API
  - Supports complex relationships
  - Migration support via Alembic
- **Note**: Currently locked to 1.x (migration to 2.x planned)

**Flask-SQLAlchemy** (`>3`)
- **Purpose**: Flask integration for SQLAlchemy
- **Why Chosen**:
  - Request-scoped sessions
  - Easy configuration
  - Flask-specific helpers

**Flask-Migrate** (`3.1.0`)
- **Purpose**: Database migrations (Alembic wrapper)
- **Why Chosen**:
  - Version control for database schema
  - Auto-generates migrations from model changes
  - Environment-specific migration paths

**PyMySQL** (`^1.1.0`)
- **Purpose**: MySQL driver
- **Why Chosen**:
  - Pure Python (no C dependencies)
  - Compatible with SQLAlchemy
  - Active maintenance

### Authentication & Security

**Flask-Security-Too** (custom fork)
- **Purpose**: Authentication, authorization, 2FA
- **Why Chosen**:
  - Complete security solution (login, registration, password reset)
  - Built-in 2FA support
  - Role-based access control
  - Password complexity checking
- **Note**: Using custom fork for project-specific enhancements
- **Repository**: `https://github.com/Plenitude-Consulting/flask-security`

**Authlib** (`>1.0`)
- **Purpose**: OAuth2 server implementation
- **Why Chosen**:
  - Standards-compliant OAuth2
  - Client credentials grant for API authentication
  - Well-maintained and documented

**bcrypt** (`==4.0.1`)
- **Purpose**: Password hashing
- **Why Chosen**:
  - Industry standard for password hashing
  - Configurable work factor
  - Resistant to brute-force attacks

**zxcvbn** (`^4.4.28`)
- **Purpose**: Password strength estimation
- **Why Chosen**:
  - Realistic password strength checking
  - Pattern recognition (keyboard patterns, dates, etc.)
  - User-friendly feedback

**cryptography** (`>=43`)
- **Purpose**: Cryptographic operations
- **Why Chosen**:
  - Comprehensive crypto library
  - Used for token encryption, secure random generation
  - Well-audited

**Flask-Talisman** (`^1.0.0`)
- **Purpose**: Security headers (CSP, HSTS)
- **Why Chosen**:
  - Easy CSP configuration
  - HSTS support
  - XSS protection headers

**Flask-WTF** (`>=1.2,<2.0`)
- **Purpose**: Form handling and CSRF protection
- **Why Chosen**:
  - Automatic CSRF protection
  - Form validation
  - Integration with Flask-Security

**qrcode** (`^7.4.2`)
- **Purpose**: Generate QR codes for 2FA setup
- **Why Chosen**: Simple API, no dependencies on external services

### Rate Limiting & Caching

**Flask-Limiter** (`3.1.0` with Redis extra)
- **Purpose**: Rate limiting
- **Why Chosen**:
  - Flexible rate limit strategies
  - Redis backend for distributed systems
  - Per-route and global limits

**Redis** (`^4.6.0`)
- **Purpose**: Caching and rate limit storage
- **Why Chosen**:
  - Fast in-memory storage
  - Expiration support
  - Pub/sub for future real-time features

### Data Validation & Serialization

**Pydantic** (`>=2.0`)
- **Purpose**: Data validation and settings
- **Why Chosen**:
  - Type-safe data validation
  - Automatic validation from type hints
  - Fast (written in Rust)
  - Excellent error messages

**Pydantic-Settings** (`^2.5.2`)
- **Purpose**: Settings management with validation
- **Why Chosen**:
  - Type-safe configuration
  - Environment variable loading
  - Validation at startup

### API & Data Handling

**Flask-RESTful** (`0.3.10`)
- **Purpose**: REST API resources
- **Why Chosen**:
  - Simple resource-based API design
  - Request parsing
  - Output formatting

**Flask-CORS** (`>=6.0`)
- **Purpose**: Cross-Origin Resource Sharing
- **Why Chosen**:
  - Selective CORS for API endpoints
  - Simple configuration

**Flask-JWT-Extended** (`>=4.2.1`)
- **Purpose**: JWT token handling
- **Why Chosen**:
  - Stateless authentication
  - Token refresh support
  - Flexible claims

**marshmallow** (via Flask-Security)
- **Purpose**: Object serialization/deserialization
- **Why Chosen**:
  - Complex object → JSON conversion
  - Schema validation
  - Nested object support

### Data Processing

**openpyxl** (`3.0.7`)
- **Purpose**: Excel file generation
- **Why Chosen**:
  - Read/write Excel 2010 files
  - Rich formatting support
  - Export ratings to Excel

**pandas** (transitive dependency)
- **Purpose**: Data analysis and manipulation
- **Why Chosen**:
  - Data transformation
  - CSV/Excel processing
  - Statistical operations

**python-dateutil** (`^2.8.2`)
- **Purpose**: Date parsing and manipulation
- **Why Chosen**:
  - Flexible date parsing
  - Timezone handling
  - Relative date calculations

**deepdiff** (`>=8.6.1`)
- **Purpose**: Deep object comparison
- **Why Chosen**:
  - Compare complex nested objects
  - Identify exact changes
  - Audit trail diff generation

### Content & Formatting

**Markdown** (`3.3.4`)
- **Purpose**: Markdown to HTML conversion
- **Why Chosen**:
  - Rich text content for news feed
  - Safe HTML generation
  - Extension support (code highlighting, tables)

**micawber** (`0.5.3`)
- **Purpose**: oEmbed support (embed YouTube, Twitter, etc.)
- **Why Chosen**:
  - Automatic media embedding
  - Multiple provider support

**MarkupSafe** (`>=2.1,<3.0`)
- **Purpose**: Safe string handling for templates
- **Why Chosen**:
  - XSS prevention
  - Auto-escaping in Jinja2
  - Unicode support

**Flask-WeasyPrint** (`1.1.0`)
- **Purpose**: PDF generation from HTML
- **Why Chosen**:
  - High-quality PDF output
  - CSS support for styling
  - Export ratings as PDF reports

**Pillow** (`10.3`)
- **Purpose**: Image processing
- **Why Chosen**:
  - Image resizing/cropping
  - Format conversion
  - User avatar processing

### Utilities

**python-dotenv** (`^1.0.0`)
- **Purpose**: Load environment variables from .env file
- **Why Chosen**:
  - Simplifies local development
  - Standard approach for env management

**dotty-dict** (`^1.3.1`)
- **Purpose**: Nested dictionary access with dot notation
- **Why Chosen**:
  - Access `config['database']['host']` as `config['database.host']`
  - Cleaner configuration access

**treelib** (`^1.6.4`)
- **Purpose**: Tree data structure
- **Why Chosen**:
  - Hierarchical data representation
  - Used for organizational hierarchies

**tabulate** (`^0.9.0`)
- **Purpose**: Pretty-print tables
- **Why Chosen**:
  - CLI output formatting
  - Multiple output formats (plain, grid, markdown)

**tqdm** (`^4.66.1`)
- **Purpose**: Progress bars
- **Why Chosen**:
  - User feedback for long operations
  - CLI and notebook support

**rich** (`^12.0.0`)
- **Purpose**: Rich terminal output
- **Why Chosen**:
  - Colored output
  - Tables and progress bars
  - Better CLI UX

**nanoid** (`^2.0.0`)
- **Purpose**: Unique ID generation
- **Why Chosen**:
  - URL-safe IDs
  - Shorter than UUID
  - Collision-resistant

**passlib** (`*`)
- **Purpose**: Password hashing utilities
- **Why Chosen**:
  - Multiple hashing algorithm support
  - Legacy hash migration

**PyYAML** (`^6.0`)
- **Purpose**: YAML parsing
- **Why Chosen**:
  - Configuration file format
  - More readable than JSON for complex configs

**beautifulsoup4** (`^4.12.2`)
- **Purpose**: HTML/XML parsing
- **Why Chosen**:
  - Web scraping for data import
  - HTML cleaning/sanitization

**requests** (`^2.32.4`)
- **Purpose**: HTTP client
- **Why Chosen**:
  - Simple API for HTTP requests
  - External API integration
  - Industry standard

**sshtunnel** (`^0.4.0`)
- **Purpose**: SSH tunneling for database connections
- **Why Chosen**:
  - Secure database access
  - Production database access via bastion host

**pypyr** (`^5.9.1`)
- **Purpose**: Task runner and pipeline automation
- **Why Chosen**:
  - Complex data processing workflows
  - YAML-based pipeline definitions

**pip-licenses** (`^5.0.0`)
- **Purpose**: List all dependency licenses
- **Why Chosen**:
  - License compliance checking
  - Export license information

### Development & Testing

**pytest** (`^7.4.0`)
- **Purpose**: Testing framework
- **Why Chosen**:
  - Modern testing features
  - Fixture system
  - Plugin ecosystem
  - Better than unittest

**coverage** (`^7.2.7`)
- **Purpose**: Code coverage measurement
- **Why Chosen**:
  - Line and branch coverage
  - HTML reports
  - Integration with pytest

**ruff** (`>0.5`)
- **Purpose**: Linting and formatting
- **Why Chosen**:
  - Fast (10-100x faster than alternatives)
  - Combines multiple tools (flake8, isort, black)
  - Auto-fix capabilities
  - Modern and actively developed

**mypy** (via type checking)
- **Purpose**: Static type checking
- **Why Chosen**:
  - Catch type errors before runtime
  - IDE integration
  - Gradual typing support

**Flask-Profiler** (`^1.8.1`)
- **Purpose**: Application profiling
- **Why Chosen**:
  - Identify performance bottlenecks
  - Per-endpoint metrics
  - Web UI for results

**snakeviz** (`^2.2.0`)
- **Purpose**: Profiling visualization
- **Why Chosen**:
  - Visual call graphs
  - Interactive exploration
  - Better than text output

**setuptools** (`^80.8.0`)
- **Purpose**: Package building
- **Why Chosen**: Required for some dependencies

### Dependency Management

**Poetry** (build system)
- **Purpose**: Dependency management and packaging
- **Why Chosen**:
  - Modern dependency resolver
  - Lock file for reproducibility
  - Virtual environment management
  - Better than pip + requirements.txt
  - Separates dev dependencies

---

## Summary

These coding practices ensure:

### Maintainability
- Clear architectural boundaries (Domain-Driven Design)
- Service layer abstracts business logic
- Modules organized by domain, not technical function
- Single Responsibility Principle enforced

### Security
- Multiple security layers (defense in depth)
- OAuth2 for API authentication
- Password security (hashing, complexity, breach checking, history)
- Account locking prevents brute-force
- Comprehensive audit trail for compliance
- Security headers (CSP, HSTS)

### Testability
- Fixture-based testing with pytest
- Test isolation (clean database per test)
- Integration tests for workflows
- 80%+ code coverage target
- Separate test configuration

### Type Safety
- Type hints on all public functions
- Protocol classes for interfaces
- Dataclasses reduce boilerplate
- Enums prevent magic strings
- Static type checking with mypy

### Scalability
- Service layer enables horizontal scaling
- Repository pattern abstracts data access
- Stateless services
- Redis for distributed rate limiting
- Blueprint organization enables microservices extraction

### Compliance
- Audit trail logs all changes (regulatory requirement)
- User tracking (who, what, when)
- Role-based access control
- Data retention policies

### Code Quality
- Automated linting (ruff)
- Static type checking (mypy)
- Dependency management (Poetry)
- Custom exceptions for error handling
- Structured logging
- Comprehensive documentation

### Developer Experience
- Environment-based configuration
- CLI tools for administration
- Comprehensive documentation (README, CLAUDE.md, this file)
- Clear import organization
- Consistent code style

These practices have been proven in production for an AML compliance application handling sensitive financial data and regulatory requirements.
