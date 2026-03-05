package com.bank.transaction.model;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Entity
@Table(name = "transactions")
public class Transaction {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "reference_number", nullable = false, unique = true)
    private String referenceNumber;

    @Enumerated(EnumType.STRING)
    @Column(name = "transaction_type", nullable = false)
    private TransactionType transactionType;

    @Column(name = "source_account_id")
    private Long sourceAccountId;

    @Column(name = "target_account_id")
    private Long targetAccountId;

    @Column(name = "amount", nullable = false, precision = 19, scale = 4)
    private BigDecimal amount;

    @Enumerated(EnumType.STRING)
    @Column(name = "status", nullable = false)
    private TransactionStatus status;

    @Column(name = "description")
    private String description;

    @Column(name = "created_at", updatable = false)
    private LocalDateTime createdAt;

    public Transaction() {}

    @PrePersist
    protected void onCreate() {
        createdAt = LocalDateTime.now();
        if (status == null) status = TransactionStatus.COMPLETED;
    }

    // Getters
    public Long getId() { return id; }
    public String getReferenceNumber() { return referenceNumber; }
    public TransactionType getTransactionType() { return transactionType; }
    public Long getSourceAccountId() { return sourceAccountId; }
    public Long getTargetAccountId() { return targetAccountId; }
    public BigDecimal getAmount() { return amount; }
    public TransactionStatus getStatus() { return status; }
    public String getDescription() { return description; }
    public LocalDateTime getCreatedAt() { return createdAt; }

    // Setters
    public void setId(Long id) { this.id = id; }
    public void setReferenceNumber(String referenceNumber) { this.referenceNumber = referenceNumber; }
    public void setTransactionType(TransactionType transactionType) { this.transactionType = transactionType; }
    public void setSourceAccountId(Long sourceAccountId) { this.sourceAccountId = sourceAccountId; }
    public void setTargetAccountId(Long targetAccountId) { this.targetAccountId = targetAccountId; }
    public void setAmount(BigDecimal amount) { this.amount = amount; }
    public void setStatus(TransactionStatus status) { this.status = status; }
    public void setDescription(String description) { this.description = description; }
    public void setCreatedAt(LocalDateTime createdAt) { this.createdAt = createdAt; }

    // Manual builder
    public static Builder builder() { return new Builder(); }

    public static class Builder {
        private String referenceNumber;
        private TransactionType transactionType;
        private Long sourceAccountId;
        private Long targetAccountId;
        private BigDecimal amount;
        private TransactionStatus status;
        private String description;

        public Builder referenceNumber(String v) { this.referenceNumber = v; return this; }
        public Builder transactionType(TransactionType v) { this.transactionType = v; return this; }
        public Builder sourceAccountId(Long v) { this.sourceAccountId = v; return this; }
        public Builder targetAccountId(Long v) { this.targetAccountId = v; return this; }
        public Builder amount(BigDecimal v) { this.amount = v; return this; }
        public Builder status(TransactionStatus v) { this.status = v; return this; }
        public Builder description(String v) { this.description = v; return this; }

        public Transaction build() {
            Transaction t = new Transaction();
            t.referenceNumber = this.referenceNumber;
            t.transactionType = this.transactionType;
            t.sourceAccountId = this.sourceAccountId;
            t.targetAccountId = this.targetAccountId;
            t.amount = this.amount;
            t.status = this.status;
            t.description = this.description;
            return t;
        }
    }

    public enum TransactionType { DEPOSIT, WITHDRAWAL, TRANSFER }
    public enum TransactionStatus { PENDING, COMPLETED, FAILED, REVERSED }
}
