# Distributed Systems Architect 101: Consistency Models

> A practical architect-level guide to consistency in distributed systems — understanding tradeoffs, guarantees, real-world implementations, and system design decisions.

---

# Table of Contents

1. Introduction
2. What is Consistency?
3. Why Consistency Exists
4. The Core Distributed Systems Tension
5. Consistency Spectrum
6. Strong Consistency
7. Eventual Consistency
8. Causal Consistency
9. Read Your Writes
10. Monotonic Reads
11. Session Consistency
12. Linearizability
13. Why Modern Systems Mix Models
14. Real World Examples
15. Quorums
16. Consensus Algorithms
17. Vector Clocks
18. CRDTs
19. Common Failures
20. Final Takeaways

---

# 1. Introduction

Consistency is one of the foundational concepts in distributed systems.

Almost every large-scale architecture—payments, messaging systems, search systems, databases, caches, social media platforms, and event-driven systems—eventually reaches the same question:

> When data changes in one place, when and how should everyone else see that change?

At small scale this sounds simple.

At global scale—with:

- Multiple regions
- Replicas
- Queues
- Caches
- Network failures
- Replication lag
- Partitions

Consistency becomes one of the most important architectural tradeoffs.

---

# 2. What is Consistency?

Consistency models define the rules governing:

- **when**
- **how**
- **under what guarantees**

updates become visible across distributed systems.

Architecturally consistency answers:

> "If one node writes data now, what guarantees do all other nodes have about seeing that write?"

Example:

User updates profile:

```text
Region A:

Name = "John Smith"
```

Immediately after:

```text
Region B:

GET /profile
```

Question:

Should Region B return:

```text
John Smith
```

Possible answers:

- Yes, always
- Eventually
- Depends on routing
- Depends on conditions

These answers become consistency models.

---

# 3. Why Consistency Exists

Single machine systems are easy.

```text
Application
      ↓
   Database
```

Single source of truth.

No ambiguity.

No replication.

No network failures.

Distributed systems look very different:

```text
                    Region A
                       │
                       │
        ┌──────────────┼─────────────┐
        │              │             │
        ▼              ▼             ▼

   Replica1      Replica2      Replica3

        │             │             │
        └────Caches / APIs / Queues─┘
```

Now introduce:

- Network failures
- Replication lag
- Partial failures
- Retries
- Async processing
- Cross-region latency

Suddenly:

> Not every node sees changes at the same time.

Consistency models define the system behavior.

---

# 4. Core Distributed Systems Tension

Consistency competes with:

- Availability
- Latency
- Partition tolerance

This leads to the famous:

## CAP Theorem

During network partitions:

You can generally choose:

### Option A

Strong consistency

or

### Option B

High availability

But not both simultaneously.

Example:

Global database:

```text
India Cluster
      ↔
US Cluster
```

Suppose communication fails.

Option A:

```text
Block writes
```

Preserve consistency.

---

Option B:

```text
Allow writes
```

Preserve availability.

But replicas may diverge.

Most real systems choose based on business requirements.

---

# 5. Consistency Spectrum

Think of consistency as a continuum:

```text
Strong -------------------------------------- Weak

Correctness                    Availability + Latency
```

Different systems operate at different points.

---

# 6. Strong Consistency

## Guarantee

After write succeeds:

```text
write(x=5)

read(x)
```

Always:

```text
5
```

No stale reads.

Every node behaves like a single database.

---

Typical architecture:

```text
Client
    ↓
Leader
    ↓ synchronous replication

Replica1
Replica2
Replica3
```

Reads only happen after replication succeeds.

---

## Example

Bank account:

```text
Balance = 1000

Withdraw = 500
```

No node should ever show:

```text
Balance =1000
```

after withdrawal completes.

---

## Advantages

- Easier mental model
- Strong correctness
- Prevents anomalies
- Transaction friendly

---

## Drawbacks

- Higher latency
- Lower availability
- Expensive across regions

---

## Use Cases

- Payments
- Banking
- Inventory systems
- Reservation systems
- Financial ledgers

---

# 7. Eventual Consistency

## Guarantee

If no more writes happen:

All replicas eventually converge.

No guarantee on *when*.

---

Example:

User updates profile photo.

Replica A:

```text
New image
```

Replica B:

```text
Old image
```

Minutes later:

```text
All replicas → New image
```

---

Architecture:

```text
Client
   ↓
Leader
   ↓ async replication

Replica1
Replica2
Replica3
```

---

## Advantages

- Extremely scalable
- Fast writes
- Highly available

---

## Drawbacks

- Stale reads
- Hard debugging
- Conflict resolution complexity

---

## Uses

- Social feeds
- Likes
- Analytics
- Search
- Caching systems

---

# 8. Causal Consistency

Guarantee:

Cause-effect ordering is preserved.

Example:

Message 1:

```text
I got promoted
```

Message 2:

```text
Party tonight
```

Users should never see:

```text
Party tonight
```

before:

```text
I got promoted
```

because Message2 depends on Message1.

---

Uses:

- Chat systems
- Collaborative systems
- Timelines

---

# 9. Read Your Writes

Guarantee:

Users immediately observe their own updates.

Implementation:

```text
User Session
      ↓
Sticky Routing
      ↓
Replica
```

Useful for:

- Profile updates
- Settings pages
- Dashboards

---

# 10. Monotonic Reads

Guarantee:

Once a user sees version X:

Never go backward.

Bad:

```text
Read1:100

Read2:90

Read3:100
```

Users should not experience time travel.

Common implementation:

Sticky sessions.

---

# 11. Session Consistency

Combination of:

- Read your writes
- Monotonic reads

Widely used in cloud systems.

---

# 12. Linearizability

Gold standard consistency.

Guarantee:

Operations appear globally ordered.

Internally implemented using:

- Consensus
- Leader election
- Quorums

Use cases:

- Distributed locks
- Metadata systems
- Configuration systems

---

# 13. Why Modern Systems Mix Consistency Models

Real systems rarely choose one model.

Example:

Large e-commerce:

Inventory:

```text
Strong
```

Recommendations:

```text
Eventual
```

Cart:

```text
Session consistency
```

Analytics:

```text
Eventual
```

Modern architecture:

```text
OLTP DB
    ↓
CDC
    ↓
Kafka
    ↓

Search
Analytics
Caches
ML systems
```

Different downstream systems need different guarantees.

---

# 14. Real World Examples

## Instagram Feed

```text
Primary DB
      ↓
Kafka
      ↓
Consumers

Feed Cache
Search
Recommendations
```

Users do not immediately see updates.

Reason:

Eventual consistency reduces latency.

---

## DNS

Massively eventually consistent.

Update:

```text
example.com
```

Some regions still return old IP.

Eventually all converge.

---

# 15. Quorums

Definitions:

```text
N = replicas

R = read quorum

W = write quorum
```

Rule:

```text
R + W > N
```

Example:

```text
N=3
R=2
W=2
```

Guarantees overlap.

---

# 16. Consensus Algorithms

Common algorithms:

- Paxos
- Raft

Provide:

- Leader election
- Replication ordering
- Failure handling

---

# 17. Vector Clocks

Used to track:

- causality
- ordering
- conflicts

Example:

```text
NodeA=[2,5,1]

NodeB=[2,6,1]
```

Useful in eventually consistent systems.

---

# 18. CRDTs

Conflict-Free Replicated Data Types.

Example:

```text
+1
+1
+1
```

Safely merged:

```text
3
```

Useful in collaborative systems.

---

# 19. Common Failures

## Lost Writes

```text
Replica A: x=5

Replica B: x=7
```

Network partition.

Who wins?

---

## Split Brain

Two leaders accept writes.

Disaster.

---

## Stale Reads

Cache:

```text
old value
```

Database:

```text
new value
```

Users see stale data.

---

## Write Skew

Concurrent operations violate constraints.

Subtle and difficult bug.

---

# Final Takeaway

Consistency is not:

> "How do I keep all nodes identical?"

Consistency is:

> "What guarantees do I need and what am I willing to sacrifice?"

Strong architects do not maximize consistency.

They choose the **minimum guarantees required for correctness while maximizing scale, availability, and performance.**
