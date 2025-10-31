package tw.waterballsa.bddworkshop.entity;

import jakarta.persistence.*;
import jakarta.validation.constraints.Pattern;

/**
 * 遊戲實體，代表一個 1A2B 遊戲的狀態和資訊
 */
@Entity
@Table(name = "game")
public class Game {

    /**
     * 遊戲的唯一識別碼
     * 格式: 3-5 位的字母或數字組合
     */
    @Id
    @Pattern(regexp = "^[a-zA-Z0-9]{3,5}$")
    @Column(length = 5)
    private String id;

    /**
     * 遊戲當前狀態
     * 可能值: Waiting for player, Guessing, Game over 等
     */
    @Column(nullable = false)
    private String status;

    /**
     * 獲勝玩家的 ID（僅當遊戲結束時有值）
     * 可能值: P1, P2
     */
    @Column
    private String winnerId;

    // Default constructor for JPA
    public Game() {
    }

    // Constructor with all fields
    public Game(String id, String status, String winnerId) {
        this.id = id;
        this.status = status;
        this.winnerId = winnerId;
    }

    // Getters and Setters
    public String getId() {
        return id;
    }

    public void setId(String id) {
        this.id = id;
    }

    public String getStatus() {
        return status;
    }

    public void setStatus(String status) {
        this.status = status;
    }

    public String getWinnerId() {
        return winnerId;
    }

    public void setWinnerId(String winnerId) {
        this.winnerId = winnerId;
    }

    @Override
    public String toString() {
        return "Game{" +
                "id='" + id + '\'' +
                ", status='" + status + '\'' +
                ", winnerId='" + winnerId + '\'' +
                '}';
    }
}
